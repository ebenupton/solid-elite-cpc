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
- LL9 head (54_b4y.py): OR A for the TYPE/NEWB sign tests and ADD HL for shpcol cleared the carry that EE51's RTS hands to
  EE55's first DORND (a ship turning into an explosion), so RAND, then the stardust respawns, diverged (t_monkey iter 3845:
  first recorded as a front-view stardust STL1 divergence; STL1 was right). BIT 7 and EX AF,AF' around the ADD now.
- R_DISCROWS' r_dmb (21_raster2 rzm): the native split visits only R_PRDYA..R_PRDYZ as rows that may be dirty, but
  f_discdirty (a change of disc colour) folds the old disc into DIRTY outside them; a sun drawn over the last planet's
  rows was half painted (s00006 iter 228, the "sights" box). gz_dd sets zddf (rt.asm): the next r_dmb checks every row.
- f_discspans (60_frame fdk_chk/gzdc_end): the port kept only the planet's rows, with its own key and end rules (LB6_B804,
  gone). It now follows the BBC's fdk_*/F_DROK (&1BBA) exactly, so it reuses R_NDISCL/R as they are when the key matches,
  even after R_DISCROWS' or f_disc2's empty-row fills have emptied them, as the BBC does (s00006 iter 447: the BBC draws
  no sun on the first front frame after a side view, and the port drew one). R_POLY clears F_DROK (_PA; gzsh_dr, which
  enters past it). s00006 is identical through 12000 iterations, s00011's screen difference (iter 7365) is gone too.
- Masks (tools/livemask.mjs): a byte never accessed again before the run stops is now dead (was live). Sessions that end
  docked failed for thousands of iterations on scratch the BBC never touches again: LSX &D4 (F_FRAME's scratch, not put
  back; the game no longer reads it), XX &3C-&3F, widget &97 (s00008, s00009, s00010, s00011, t_monkey after 4606;
  checked with RWATCH: no access at all after the first difference). TAILSKIP is no longer needed. The sessions' kept
  live.dead files were made by the old rule: regenerate (node tools/livemask.mjs session DIR OUT) before comparing.
- Masks: F_FRAME's copy window opened only on the instruction hook at ff1, which jsbeeb sometimes does not call (an
  interrupt taken there); that frame's keep and restore then counted as uses (s00017: K4 &22, a raster scratch value the
  BBC's F_FRAME keeps, live for 395 iterations). It now opens at the taken BEQ ff1 or any instruction of the keep chain.
  LMDBG=offset prints how one byte's snapshots resolve. s00017 (and its screen difference at 7920, gone on this branch)
  is identical with a remade mask.
Open: none known (gate 60259 POISON=0, live+POISON pass). Uncovered gaps and what reaches them: below.

Coverage candidates (branch of 30 November, evening). Existing candidates had saturated (the failed sessions' traces added 24
BBC instructions between them), so new behaviours reach the gaps. Harness only; the BBC replays what the game read, as ever.
- emu/agent.patch: the harness's own changes to the player (elite-agent/cplayer stays untouched; buildagent.sh patches a copy;
  regress.sh's frozen-harness hash includes the patch). SUNVIEW=1: after each arrival fly round the planet to its far side from
  the sun (beside it, then behind it, a varying distance off the sun's line) and look back at a point between the two for SVLOOK
  (45) s: both discs on screen. DOCKCOMP=1: with the station in reach dock by the docking computer (C), hands off; keyboard only
  (JOYSTICK=0): DOKEY's DK15 lets the stick overwrite the computer's pitch and roll.
- cpca monkey: MDISC=1 (disc menu: 5 N, i.e. YESNO; 3 and 4 with no such drive; 1 ZZ 0: File not found, NEWBRK), MEQUIP=1
  (Equip Ship: any item, any laser view; already fitted, refunds), MKEYS=1 (in a pause Q S and the volume keys; docked, the
  charts with SHIFT-cursor, TT17's speedup). The docked scripts fire on Status whenever nothing is queued, three times a docking, and
  park the player meanwhile (its frames stop; the key queue counts its own, aqf): the player never left Status quiet for the
  2 s the old docked monkey waited for, so no docked monkey tap had ever run. Fixed too: while a monkey tap is next the player's
  held keys are let go (RDKEY sees only the highest key down: a pause during a fight, A+SPACE held, never saw DELETE and hung).
- cmdr.py: TRIBBLE field, trumbles preset (the Master never sells Trumbles, but a save can hold them).
- regress_pick.py: sunview, discmenu, dockcomp, equip, trumbles (the monkey always on for MDISC/MEQUIP/MKEYS).
  MDISC=2-5 forces one disc script (0-3).
Port bug found (MDISC script 3, session dm6: BBC replay EVENT MISMATCH, one RDKEY too many on the CPC after the menu's exit):
- NEWBRK's JMP SVE (2F79) after a disc error. NEWBRK puts SP back as SVE_C found it (TXS from zspsave), so the stack's top
  return is the SVE stub's 1F62, in the stub's own segment, called directly; the far JMP through G<s> pushed zret<NEWBRK's
  segment>, and the stub's return ran C040 of the wrong segment: on into the title loop (TL1's RDKEY). Now @JX LM_1F5C
  (11_disc.py; link.py @JX: a far jump that pushes nothing, LD HL,t : JP zfN<seg>). The player's own failed loads ("not
  found") took the same path. Gate 60259 POISON=0, live+POISON pass; the session now identical (dm7, 9 File-not-found errors).
Port bug found (s00030, gal2 optimal, CMDR=gal2 with the monkey: SCREEN differs at iter 1403, framebuffer 1 only; reproduced on
4724ffa with a remade mask, state identical throughout):
- PC_ROWS' cache (30_planet: a port invention; the BBC makes the rows on every call). Its moved-rows path ztr (records held
  by pf_hold and moved by (dx, dy), the disc moved with them) sets R_NDN/R_NDXi[r+dy] from last call's row r. That assumes
  last call's spans were the disc's as fdk_build makes them. But f_discspans keeps R_NDISCL/R as they are when its key
  matches, even after rows have been emptied (as the BBC does, see s00006 above). Rows are emptied by a frame with no disc
  (f_discs' fds9: R_DISCROWS empties all the old rows, F_DROK untouched) or by f_disc2 emptying the old second disc's rows
  (fd29). Here the monkey's in-system jump (J, iter 1401) left frames 1400-1402 keeping all-empty rows (NDISCL 255 on
  4B..75). On empty rows every crossing flips the colour, so R_NDN was &80 on 51..5A. At 1403 the disc moved by dy = 7 and
  was built again, and the BBC made new rows from the real spans. The port moved the empty-row results instead: colour B
  (the beach ball's second colour) on rows 58..61 where the BBC has it on row 54 (PCPEEK at R_DISCROWS: R_NDN, R_NDX0-2).
  Fix: gzds9 and gzd29 (61_frame2) call rwsarm once (zrwst, rt.asm). rwsarm points PC_ROWS' entry (LD A,(zcver)) at
  rwsstub, so every call makes its rows in full, with neither the plain hit nor ztr. The entry is put back at the first
  call whose spans are whole for certain: F_DROK clear (built this frame by fdk_mv). Nothing changes on the usual path
  (gate: 12 arms in 10000 iterations, the same 5697 full makes). A first version also scanned NDT..NDB for empty rows, to
  end it at a kept frame. It cost nothing at run time, but its 40 more bytes moved kzpart's layout (cut 22.8 against
  20.6): 60317 NOPs/iter. Without the scan the layout is the old one.
  The session is now identical to the BBC for all 8000 iterations (state and both framebuffers, remade mask). Gate 60259
  POISON=0, live+POISON pass.
- tools/sessat.sh used a blank data disc; it now uses the session's own (disc.dsk), as replay.sh does (CMDR sessions).
Port bug found (s00036, gal5 fair, CMDR=gal5 SKEW=317 MONKEY=48576911:5, 16000 it; build dc850a9ee7fd): the BBC replay printed
EVENT MISMATCH want K got M at event 61014 (iter 6526) and spun at 100% CPU for 47 minutes (harness bug, below). At 6526 the BBC
died (KTRACE: a second RDKEY from TL1, the title loop) where the CPC flew on. The first difference was much earlier: state at
iter 3051 (RAND and the stardust SX..SZL, remade mask), then buffer 0 from 3134 (stardust dots after the next launch).
- 3051 is a death with '?' (KY1, K &68) held. DEATH zeroes DELTA and calls M% (H_MFRAME) in its loop; M%'s speed-down
  (DEC DELTA : BNE : INC DELTA) wraps 0 to 255, then 254... (the BBC does it too: DELT4 &3FC0). With DELTA = 255 STARS1's
  tag DELTA+1 is 0 and stlk becomes BRA: every star goes through stlx, where DELTA >= z always takes stl_dvs (DVID4).
  The native front stardust (40_logic lz_qm, a mzqc miss) tested z < DELTA+1 with lz_dl = DELTA+1, which wrapped to 0:
  never true, so it took the log path. Star 11 came out with |x| >= 120 and was killed (an extra KILL1: three DORNDs),
  so RAND was off from then on. Found by RWATCH on RAND (BBC) against WLOG (cpca): the extra respawn at the native lz_k
  (PCDUMP lz_k, PCDCFG=01), then PCPEEK at STL1 (39AF) against PCDUMP at lz_body for the star's SX..SZL and DELT4.
  Fix: lz_dl holds DELTA (LD A,DELTA : CP L : JP NC,lz_dvs, the 6502's CMP Q : BCS); lz_lg's patch reads z from C
  (LD L,C: 0x2669). Same bytes, same NOPs: kzpart's layout is unchanged (60259). Gate 60259 POISON=0, live+POISON pass.
  The old session's CPC replay on the fixed build is identical to its BBC replay through 6526 (where the BBC died
  on inputs the buggy CPC had chosen). The session run again with its config on the fixed build (6a69f939e4cb; the
  agent's events are the same as the old run's through event 48407, past the death at 3051) PASSes: BBC replay 16000
  iterations with no bad event, remade mask, identical through 16000 iterations (state and both framebuffers). Kept
  as /Users/ebenupton/elite_cpc_up/sessions/cov/s36f (events gzipped).
- Harness: bbcsess.mjs throws EventMismatch on any event mismatch (kind, DKS5 key, joystick channel; LENIENT=1 for the
  old print-and-go-on), so a key wait the events can no longer feed does not spin to maxSecs. replay_bbc.mjs catches it
  and ends with "replayed N bad events 1 first bad E ... err EVENT MISMATCH want K got M ... at event E (iter I)",
  exit status 1; session.sh writes "FAIL <iters> BBC replay: EVENT MISMATCH ..." (the mismatch line) to result,
  which regress.sh logs as the first divergence. livemask.mjs catches it too, writes the masks up to there and says
  LIVEMASK FAIL (for debugging a failed replay: cmpagent with the partial mask). replay_bbc KTRACE=iter: a line per RDKEY
  (caller as runElite names it: DOKEY, TL1...), the BBC side of cpca's KCALLER.
Session s00037 (gal3 curious, CMDR=gal3 CURIOUS=1 SKEW=1297 AJIT=289096617, 12000 it; build dc850a9ee7fd, before the s00036
fix): STATE differs at iter 10108, RAND and the stardust SX (&0BA1..). The same bug as s00036, not a new one: the agent's only
death ("Died: reloading the last save") came at 10108 with '?' (K &68) held from 10099 on, so DELTA ran 7, 3, 1, 0 and the
death loop's M% wrapped it to 255 (the lz_qm path). Copy: /Users/ebenupton/elite_cpc_up/sessions/fail_s00037.
- The mask made again by the current livemask.mjs (live2.dead) is byte for byte the session's live.dead. With it the
  session's own CPC snapshots still differ first at 10108. A CPC replay of the events on the old frozen build (rpold)
  differs at 10108 too: the failure is the build's, not the agent's. A CPC replay on master (6a69f939e4cb, rp1) is identical
  for all 12000 iterations, with either mask. Between the two builds the port's only change is cc923fa (40_logic lz_qm).
- The config run again on master (rerun) PASSes: BBC replay 12000 iterations with no bad event, remade mask, identical
  through 12000 iterations (state and both framebuffers). Its CPC snapshots match the old run's through 10107. Its events
  are not the same as the old run's, though: from iter 3170 (docked, DELTA 0) one key lands one RDKEY earlier. The old
  build run again replays its own events exactly (oldagain, 3300 it), so the agent is deterministic for a given build;
  the shift comes from the build. It changes no game state.
- Gate on master 3959d55: 60259 NOPs/iter with POISON=0, live+POISON pass (62060 poisoned). No port or harness change.
Port bug found (s00074, m2debrief optimal, CMDR=m2debrief SKEW=2399, 16000 it; build 6a69f939e4cb): BBC replay DKS5 KEY
MISMATCH want 81 got 1 at event 70373 (iter 2386). Copy: /Users/ebenupton/elite_cpc_up/sessions/fail_s00074. Nothing to do with
the mission: it is the end of an ordinary hyperspace countdown (H at ~2310, Ersodi to Birera), ee5's JSR CTRL (LDA #1 : DKS5).
- A remade mask (livemask stops at the mismatch: 2386 iterations) and a CPC replay are identical through 2386 (state and both
  framebuffers): the first difference is inside iteration 2386, at the DKS5 itself.
- cpca's H_DKS5 hook sits at LB4_BB5F, after zdks (10_platform), and logs z->a as the key. zdks was entered with A = 1
  (TRACEIT=2385: ece3 LD A,1, edf9 zdks) but came back with &81: the CPC's own matrix said CTRL was down. The sound IRQ
  (zirq, which writes the AY through PPI port A) was taken inside zkline between OUT F792 (port A input) and the line select;
  it left the PSG on another register and port A an output, so IN A,(F4) read 0: every key of line 2 down. The BBC's DKS5
  does SEI; zkline had no DI (zfill's fast pass has one; its slow path, real keys only, calls zkline too).
  The agent's answer (akey) was right (0), so the game state was the BBC's, but the hook recorded key &81; under the real
  keyboard this would be a spurious CTRL (a galactic jump at ee5, a mis-jump with PATG). Rare: an IRQ in a ~20 NOP window
  of a DKS5 call (a few per hyperspace and per chart cursor move), seen once in 74 sessions.
- Fix: zkline saves IFF2 (LD A,I through AF'), DI around the PSG/PPI sequence, EI after only if it was on. Gate 60259
  NOPs/iter POISON=0 (kzpart layout unchanged), live+POISON pass (62060 poisoned).
- The config run again on the fixed build PASSes: BBC replay 16000 iterations with no bad event (16 CTRL polls, none &81),
  remade mask, identical through 16000 iterations (state and both framebuffers). Its events part from the old run's at
  event 22412 (docked: one key a RDKEY later), the build-dependent shift seen in s00037. Kept (without snapshots) as
  /Users/ebenupton/elite_cpc_up/sessions/fail_s00074_fix. Harness unchanged: the hook logging zdks' A is what caught it.
Sessions (in /Users/ebenupton/elite_cpc_up/sessions/cov, all PASS, identical to the BBC); new BBC 6502 instructions over the
driver's union at s00031 (25248 of 27066 covered, 93.3%), CPC Z80 over its union for build 74eb699a60bf:
  sv1  SUNVIEW=1 CMDR=gal1, 8000 it                 401 (disc2: r_pt5xx, R_DISC2, f_disc2, f_discs)   Z80 864
  sv2  SUNVIEW=1 CMDR=gal3 CURIOUS=1 MONKEY, 12000  417 (both: 423)
  kc2  CMDR=equipped JOYSTICK=0 DOCKCOMP=1 MKEYS=1  40 (DOCKIT 19, DK4 16, DOKEY 3)                    Z80 222
  tr1  CMDR=trumbles MONKEY                         27 (TT210 Trumbles 16, SOLAR breeding 11)          Z80 51
  dm4  CMDR=rich MDISC=1 MEQUIP=1 MONKEY            62 (SVE 17, YESNO 7, EQSHP 7, CATS/DELT 5)         Z80 259
  dm7  CMDR=equipped MDISC=5 (File not found)       30 (NEWBRK 16, SVE 8, DOSNMI 3)
  (kc3, dm5, eq2: repeats.) All of them together: 557 new, 25805 of 27066 (95.3%).
Not coverable this way: FILLKL and fkdet (the keyboard hardware scan: sessions feed keys at the RDKEY/DKS5 hooks), DK15's
joystick fire button (a VIA read), the loader and one-off init; the Bitstik toggle (B in a pause flips it on every pass the key
is down: not repeatable). Catalogue and delete with a real drive would differ by design: the BBC's *CAT lists the game disc's
DFS catalogue, the port's zcat lists its commander directory (11_disc.py); delete shows the catalogue first. Left alone.
Likely unreachable on Solid (hooked to the renderer): LASLI2's direct lines, WPLS2, CIRCLE, ARCTAN (PLS4), HLOIN.

## CPC coverage carried across builds, 1 December 2026
The CPC union restarted with every build (coverage.py cpc_union), the BBC one never did, and the sessions/cov sessions were never
in any union: after each merge the CPC % fell and CPC gaps looked like port divergences that were bookkeeping.
- tools/coverage.py reseed [SESSION ...]: replays kept sessions on the build (cpca REPLAY=events, PROFCNT; CPCA/CPCAOUT pick
  regress.sh's frozen copy; JOBS=4 at once) and adds the profiles to the union as rp:<session>. Default: every sessions/cov
  session, then sessions/regress ones (finished: result and build files) newest first within RESEED_ITERS iterations (0 all).
  Once a session a build (cov/reseed.log; FORCE=1 again); the driver's own sessions run on the build are skipped.
- Desync: a replay counts only if the build reads exactly the session's events (the replay's events.txt equal to the session's,
  comments aside: every K/D/J/M in order, DKS5 keys and joystick channels; cpca REPLAY stops at the first mismatch) and runs all
  its iterations, with no WILD/NOPS/STOP etc. Else logged as desync (its replay kept in cov/rp/) and not counted. Where the
  session kept bbc.screens the replay's screen hashes are compared with the BBC's too (reported, "screens as the BBC").
- cov/cpc.sources: what fed the current union (rotated with it to cpc.<build>.sources; made from adds.log for a union begun
  before it). coverage.md has "What fed the CPC union": the gate, the sessions run on the build, the replays and the desyncs.
- regress.sh: after gate_profile, a new build is reseeded once (cov/reseed.builds; RESEED_ITERS default 200000, reseed.out).
  REGRESS_DIR=dir moves the regression directory for coverage.py and regress.sh (regress_pick.py still reads build/regress).
- add() takes cov/lock (a reseed by hand and the driver may overlap).
Measured on build 6a69f939e4cb (a scratch copy of the driver's cov/ at s00067; the machine was shared with ~9 other cpca runs):
  before                                   52654/57513 91.6%
  + sessions/cov (11, 106000 it, 620 s)    52907       92.0%   (+253: s36f 69, sv1 63, kc2 56, sv2 23, eq2 12 ...)
  + sessions/regress (41, 455000 it, 2327 s) 53143     92.4%   (+236: s00029 43, s00022 39, s00035 32, s00033 20 ...)
  About 200 iterations/s with JOBS=4 under that load (8 ms/iteration for one replay on an idle core): the whole set is about
  50 minutes a build, so the driver's default is the cov set plus the newest 200000 regress iterations (about 25 minutes).
  Only s00036 desynced (iter 6526: the death the cc923fa fix changed, as expected). s00006/08/09/10/11/17/30/37, failures on
  older builds, replay in step and their screens are now the BBC's at every iteration. Gate 60259 POISON=0, PASS.
(HLOIN is reached after all: the charts in flight, mf1/px3 below.)

Coverage candidates, 1 December (the uncovered-code synthesis' sections 2 and 3). Two port bugs found:
- DOCKIT (M:78A6 JSR TA2 : LDA Q : STA K). The CPC unions had LM_78CA, the BBC never. On the BBC TA2 falls into NORM,
  which leaves Q = SQRT of the vector's squares (LL5); DOCKIT keeps it in K for the K >= 157 test (78C6), then TYPE's sign
  (PH3 or PH2). The native NORM (50_b4.py) keeps its root in D and stores no Q (no other caller reads it), so K was a
  stale Q. Found by replaying the old regress sessions' events on this build with PROFCNT: s00007 and s00024 reach 78CA.
  s00007 iter 7676: PCPEEK (BBC) K &0D, PCDUMP (cpca) K &9F at 78C4; the BBC never reached 78CA in any of its 4 visits.
  Harmless there (TYPE &0E, positive: PH2 either way); with a negative TYPE it goes to PH3. Fix (56_dockit.py): the site
  is CALL dkitq : LD (K),A (its six bytes kept), dkitq (src/rt.asm) makes Q again from K3 as NORM's front does (QSL/QSH
  squares) and takes the floor root by odd numbers. In fixed RAM because any size change of a kzpart unit moved the
  layout: inline in DOCKIT 60285 NOPs/iter; a CALL to an RTX block 60284 (the block binds into DOCKIT's unit); a far @C
  to it 60318. s00007's replay is identical for 12000 iterations, K now &0D, &0E, &0D, &0D as on the BBC.
- R_POLY's 8-bit clipped edge (60_frame.py gzp_e8c: an edge that starts above the window, y0 < ystart) calls the 16-bit
  r7_esgen (LA_8843), which reads R_PXH (&ED0) and R_PYH (&EF0). The native vertex set-up of an 8-bit polygon writes only
  the low bytes, so the high bytes were whatever the last 16-bit polygon left (BBC: 0). Session mn2 (MINE, iter 2665,
  SCREEN only, 13 frames): a small object at the top, vertex (&85, 0); rows 1-3 spanned 125-168 where the BBC trims
  row 1 and draws 133-135 (PCPEEK at A:851A, phase B: r_ystart 1 against 2, the tables' rows 1-3). pt3 (iter 3503) and
  ps1 (iter 7350) were the same. Fix: gzp_e8c's LD A,(&27) is CALL zesg (src/rt.asm, same size again): R_PXH/R_PYH of i0
  and i1 = 0, A = (&27). mn2, pt3, ps1 identical on the fixed build (12000, 6000, 8000 iterations).
Gate after both: 60259 NOPs/iter POISON=0, live+POISON pass (62060 poisoned); kzpart's layout is the old one (cut 20.6).
Section 2, MVS5 with QQ11 not 0 (50_b4.py czCV n41/n45, the T stores r40/r44, g4s_pv186): mf1 (MFLY, screens in flight,
also in fights) runs them (n41 89 times, n45 43, g4s_pv186 6304) and is identical to the BBC: no bug. LM_32CC/nzfar: no
session reached nzfar.
New harness behaviours:
- emu/agent.patch (cplayer): CRASH=planet|sun|station|bump|all (or a mask 1 2 4 8) on every CRASHN'th arrival (default
  2): into the planet (in the safe zone, 300 s), the sun (heat), the station at full speed, or slowly (DELTA < 5: MA67's
  bump), the targets in turn; dock() skips its fights while a crash flies, and the clocks stop in fights. SUNSCOOP=1: to
  the sun until the cabin is at 224+, along its face 10 s, away until it cools. MINE=1: shoot the boulders, asteroids
  and splinters about (150 s). CARGOSCOOP=1: scoop canisters, alloys, pods; with none, shoot a trader. (A STATIONHIDE,
  the station seen behind the planet, can't be flown: the station leaves the bubble long before the planet's far side.
  CRASH=planet reaches f_behind/f_bdisc anyway.)
- cpca: DEATHKEY=1 holds '?' through DEATH's debris loop (lz_qm's DELTA 255 path). MFLY=1 (with MONKEY; five times as
  often with ships about): a screen (f4 f5 f8 f7 f6 f9) for 2-8 s then f0; H on the short chart through the countdown and
  the arrival; f4, H, f0 mid-countdown; TAB then a view; C then P; F in a pause. MDOCK=1 (a docked script): H docked, f1
  999 (Quantity?), f2 999 (ITEM?), a chart with SHIFT-cursor to an edge and a corner then O, F QQXZ (not found), f6.
  MDISC=6 (5 Y: JAMESON), 7 (save under a new name MKxx: ten and more entries), 8 (DELETE on the empty line, typing
  and DELETE in the name). The docked scripts run again when a load moves us (they had all run at Lave before LOAD).
- tools/cmdr.py presets: teorge, xeer, m1there, richbare, military, smuggler, miner (front mining laser), scooper,
  tally255, tribble1, tribbles (20000), badchk2 (CHK2 wrong, CHK right), notcmdr (TP &80: ILLEGAL, ELT2F).
- regress_pick.py: crash, sunscoop, mine, cargoscoop, mfly, mdock, discnames, discdelete, discjameson, mkeys, and the
  presets (teorge and xeer with MDOCK, richbare with MEQUIP).
Sessions (/Users/ebenupton/elite_cpc_up/sessions/cov; all PASS: BBC replay, remade mask, state and both framebuffers;
mn2, pt3 and ps1 after the R_POLY fix, by a replay on the fixed build with their masks). Gains: new 6502 instructions over
the driver's BBC union at s00072 plus the eleven older cov sessions (25846 of 27066), new Z80 over its CPC union for
6a69f939e4cb (keyed by origin, so builds compare), each alone / in this order cumulatively:
  sc1  CMDR=scoop SUNSCOOP=1                  17 / 17  (main loop part 15: scooping 16, R_FLARE)        Z80 22
  mn1  CMDR=miner MINE=1                      27 / 27  (SPLV 12, part 11 7, S_SHIP 6: splinters)         Z80 51
  cr2  CMDR=equipped CRASH=all CRASHN=1 DEATHKEY=1   50 / 33  (f_bdisc 22, part 15 17, part 10 4, f_abs16)   Z80 43
  cr3  CMDR=rich CRASH=station,bump CRASHN=1   6 / 0   (part 10 4, k_pd3)                                 Z80 19
  dd1  CMDR=equipped MDISC=8                  48 / 48  (f_delchar0 11, CHPR 9, G_DELCHAR 7, H_DEL 7, MT26) Z80 73
  dj1  CMDR=rich MDISC=6                      11 / 11  (JAMESON 8, SVE, YESNO)                           Z80 23
  dn1  CMDR=equipped MDISC=7                   0 / 0   (ten MKxx entries: the disc RTX's)                 Z80 7
  md1  CMDR=cargo MDOCK=1                     26 / 26  (dockEd 7, TT103 6, HME2 5, TT219 5)               Z80 28
  mf1  CMDR=equipped MFLY=1                   52 / 48  (HLOIN 19, STATUS 8, TT15 5, hyp, me2, MESS, MJP)  Z80 176
  mk1  JOYSTICK=0 MKEYS=1                     20 / 11  (TT17 11, TT103 6, TT102 3)                        Z80 21
  pm1  CMDR=m1there                           21 / 21  (main game loop part 4 9, KILLSHP 4, THERE 3)      Z80 42
  py1  CMDR=tally255                           3 / 3   (EXNO2 3)
  pb1  CMDR=tribble1                           3 / 3   (TT210 3)
  pc1  CMDR=badchk2                            1 / 1   (DFAULT)
  pt3  CMDR=teorge MDOCK=1                    62 / 26  (DETOK3 12, PDESC 8, TT17 10, dockEd 7)            Z80 78
  pn2  CMDR=notcmdr                            4 / 4   (LOD 4: the ILLEGAL path)                          Z80 4
  (no gain: cs2 CARGOSCOOP (canisters scooped 5 times: covered), mn2, cr3's BBC, pl1 military, pr1 richbare, px1/px3
  xeer (px3: 61 alone, all in pt3/md1/mf1), pb2 tribbles, ps1/ps2 smuggler.) All together: 279 BBC (25846 -> 26125 of
  27066, 96.5%), 508 Z80. (Measured by a standalone script against copies of the driver's unions; the live unions are
  untouched. sc1 and mn1 ran on an intermediate build: their CPC numbers are from replays on this one.)
- Harness find, open: pn1 (notcmdr, the same config as pn2) FAILed at iter 51 (STATE: CASH, QQ20, AVL). Its live CPC run
  differs from its own replay from iteration 23 (the ILLEGAL file, the menu again, the title) with byte-identical
  events (a purchase at 51 the live run made 21 iterations later); the replays on this build, on 265cad6 (the build it
  ran on) and on master are identical to the BBC for all 6000 iterations. Not found what the live run reads that the
  events don't carry; pn2 (other events) passes. Kept as /Users/ebenupton/elite_cpc_up/sessions/cov/pn1; mn2, pt3, ps1
  (the R_POLY bug) are kept as they failed too.
Dead code removed (1 December 2026, three commits; tools/zreach.py finds the candidates, tools/ovr.d/99_dead.py drops
compiled ranges, hand-written dead bodies deleted where defined). Gate 60259 -> 60188 NOPs/iter POISON=0, live+POISON pass.
- Free wins: rs_put (also wrong: it compared/stored r_wmax where the 6502 updates r_wmin); R_STARPLOT's unroll starts
  at slot 1 (R_SS+0 is never a star); R_SN is only 0 or NOST+1 (generic count loop gone); polygons unrolled for n <= 8
  and hue ramps 0-8 only, asserted on the BBC's face data by 60_frame's _fc_check (the face tool is in the reference
  repo, so the check sits in the port's build).
- tools/farw.txt and callw.txt regenerated (fresh zfar.py profile): on the same code farw alone 60248 -> 60233, the
  relayout (callw) a further 60233 -> 60148. Layout stays fragile: a later batch moved the cut 12.0 -> 12.8 (60197);
  a relayout then did not help (60238), so callw is left as of the first commit.
- x6z emit_map: an override now skips to the first item at or past its end (an override ending before a gap or data
  used to swallow the rest of its map: B4 lost 27K when 907C-907D was dropped).
- Removing a range can make code dead that only it called (BEGIN, setzp_C, fkdet, r_dw, SOFLUSH... after S%,
  COLD_C, G_INIT, r_dpb): run zreach again after each batch. F_INIT and LL21I are dead too but left: dropping them made
  link.py's leftover-refs gap fill emit &B37B-&B858 as data (+246 bytes); not looked into.
- Segment code 112029 -> 109631 bytes (merged with master's DOCKIT/zesg work), runtime free 385 -> 417 (master's dkitq
  and zesg took ~110 of the gain), fixed-data holes 783 -> 730 (the relayout shares a little more data).
- Not done: DVIDT's first steps, the DIALS clamps, NORM dzqk4-6, lzvpl (MVS5's planet path), zstrow, the stardust
  lz_off/lz_next, the szw/szk unrolls zreach flags (entered at computed offsets: not dead), fzgl (patched JR).
- Regression from the dead-code commits (found 1 December 2026: 46 of 52 kept sessions desynced on replay, "want M got
  J", and the fresh fail_s00116 failed its BBC replay). Cause: TGINT_C's eight key bytes (B7c 805F-8066, "AXFYJKUT", a
  gap after the one-byte item at 805E) vanished when S% at 8067 became an empty override. x6z emit_map emitted a data
  gap only before a compiled item, never before an override, so DKS3 compared the pause keys with whatever followed and
  toggled the wrong options (K left JSTK off: no joystick reads). Fix: emit_map emits the gap before an override under
  the same rule as before a compiled item. The only data that comes back is LB7c_805F.
- Second cause, cov/pl1 (ROW31WRITE at iter 2878; it already fails on 8a5ec61). F_SR (B6 &B836, the ships' face
  levels) is F_SRN = 180 bytes, but its SKIP is only &22: on the BBC the rest overlays F_INIT (&B858, run once). The
  port compiles F_INIT elsewhere, so link.py packed other data into the 146 bytes after F_SR. 8a5ec61's relayout put
  LB6_8865 (f_bufpatch's dirty-page table) there. A frame that recorded many faces overwrote it, f_wcov's operands
  became 0x85/0x00, R_FLARE's dirty-extent writes went into zero page (QQ10, NOSTM...), and the game left the
  session's path. Fix: x6z DATAPAD (61_frame2 sets ('B6',&B858) to F_SRN - &22): emit_gap pads the data that ends there.
- With both fixes, all 37 cov sessions replay in step (36 with screens as the BBC; s36f keeps no BBC screens). A
  fresh fail_s00116 config (teorge, MDOCK=1, 16000 iterations) PASSes through session.sh, BBC replay included. Gate
  60139 NOPs/iter POISON=0 (was 60188), live+POISON pass.
- Screen-only FAILs fail_s00252 (mkeys/curious) and fail_s00257 (cargoscoop), 2 December 2026: buffer 0 differed for
  3-4 of its frames, then healed. A real port bug, not a sampling race. On a view switch (s252: rear to front, f0)
  f_discdirty folds the old disc's spans (the rear-view planet) into DIRTY for that buffer on every row, outside
  R_PRDYT..R_PRDYB. The plain disc path (r_dla/r_dlb, a sun with no boundaries) never looks there, on the BBC too, so
  the stale extents (and a few planet pixels the sun left standing) stay until that buffer's next r_dmb (a frame with
  boundaries: R_NDF or R_PRBMODE), which checks every row and repairs them. The port's rzm only checks
  R_PRDYA..R_PRDYZ unless zddf is set, and zddf was one flag: buffer 1's r_dmb (iter 2722) cleared it, so buffer 0's
  (2723) skipped the stale rows. Fix: zddf has a bit per buffer (gz_dd sets bit F_BACK, rzm tests and clears bit
  R_PRBUF). Found with ADUMP=from:to on both sides (now a range) and the new cpca MEMDUMP=it (agent mode).
  Both sessions' own events now replay IDENTICAL (16000 and 12000 iterations, live masks); both configs rerun through
  session.sh PASS (the agent's path differs on the new build). Gate live+POISON pass (61942); POISON=0 60144 (was 60139).

## Bytes-for-cycles price r, 4 December 2026 (master cf4d049, gate 60144 POISON=0)
r = the bytes it costs to buy one NOP/iter of gate speed at the margin. A space change that costs c NOPs/iter is worth it
when it saves more than r*c bytes. Measured by annotation: executions/iter (cnt.bin) times the per-execution NOP
difference against a compact hand-written alternative, and profile ticks before and after where the change was built.
Frontier of existing speed-for-space features, sorted by bytes/NOP (extra bytes over the compact form):
  feature (compact alternative)                                   extra B   NOPs/it   B/NOP  how
  f_bounds inline in f_discs (far call)                            <=0        41      <=0   0.96/it x 43
  zwd_l/pz_zf8/zes_1/szw_j/rzs_j store runs (DJNZ loop, +4/byte)   60-126    100-300   0.2-0.9  bytes/it x 4
  dzs2t, DVID4 by 20 (CALL DVID4)                                  128       ~180     0.7   2.01/it x ~90
  mzqc stardust q-cache (log path every star)                      ~430      ~550     0.8   18.2 hits/it x ~30
  MALW LDI x37 (LD BC,37 : LDIR)                                   69        62       1.1   1.55/it x 40
  H_CIRC planet case inline (call)                                 54        41       1.3   0.96/it x 43
  dzSQT sqrt guess / szpt / zpb_s own copy (vs far call to rzs)     184-256   130-150  1.3-1.8
  szwx/szkx whole copies (CALL szw/szk)                            ~417      248      1.7
  planet row-side _u copies (one copy + CALL)                      380       150-200  ~2.2
  TIS2 inlined x3 in NORM; mzdc divide cache                       105-290   40-110   2.6
  szq1c/2c/3c A/B copies                                           664       ~190     3.5
  szkx_j/szwx_j/szk_j runs (loop)                                  120 each  24-42    3-5
  szm1t (r_lm AND r_rm), szcol, szqx 4 pages + szyp                1024-1400 140-305  4-5.3
  row-31 zd/zc thunks (G path; screen-hole bytes, not segment)     540       114      4.7
  MALW tail made twice                                             126       23       5.5
  dzmm1-32 specialised multipliers (shift-add loop)                ~1100     ~190     5.8
  zsm2 star mask                                                   256+250p  65-90    6-8
  star plot unroll stqu/stqo x20 (one copy, IX/IY loop)            ~1920     ~260     7.4
  zpb_s 62-pair run (DJNZ loop)            [REMOVED, built]        114       14.5     7.9   profile
  dzllt                                                            ~226      ~24      9-11
  gzct f_col cache; gzsh_cr 8-vertex gather (IX loop)              165-1030  12-85    12-14
  szilm/szirm (CPL); fzl_sql/sqh (abs + shared QS)                 512       35-36    14-20
  gclr_sg 62-pair clear run (2-store DJNZ loop)                    ~112      ~3.8     ~30
  MVS5 inline x16 (two subroutines)                                ~2870     ~170     ~17
  hzsc 8-vertex scan unroll                                        ~150      ~7       ~20
  zspan 62-pair run (DJNZ loop)            [REMOVED, built]        114       5.2      22    profile
  fzgt_l/r font doubling (n*17 computed)                           ~740      22-30    25-33
  gzp_dv2 8-step division (loop)                                   ~45       ~1       ~45
  zacc_set/clr per-segment variants (low RAM; fold into _x thunks) 88        1.5      59
  G<s>_<t> far thunks, all but the ~50 hottest (generic far call)  ~4640     ~10      ~460  estimate, not built
  LB4_A7E1 2x 4-step division (cold)                               ~60       ~0.1     >300
Cheapest speedups still available (hand-written): pz_ztd/ztu set H = D = &0E once, not per row (built: +13 B, -20.1
NOPs, 0.65 B/NOP); star erase zse_l unrolled x4 (built: +24 B, -17.7 NOPs, 1.4 B/NOP); unroll x2 of the remaining
DJNZ loops gzs_b2, fzfs_x, pz_zkb2, czCDvl10 (DVID3B2's shift, by computed entry) ~1.5-3 B/NOP, ~50 NOPs in all;
zse_l full jump-in unroll ~3.5; hand rewrites of the remaining compiled warm/hot code: compiled code at >= 1/it is
914 B and 1289 NOPs/it (5.4 NOPs per 6502 instruction, about 3x the BBC's 1.5), at 0.1-1/it 3534 B and 1103 NOPs,
at 0.01-0.1/it 4326 B and 208 NOPs (6502-labelled runs of at most 10 Z80 instructions a label, vsync waits excluded).
Hand Z80 runs these at roughly 1.5-2 NOPs and 2-2.5 bytes per 6502 instruction, so a rewrite SAVES both: about
-0.5 B/NOP (hot), -1 (warm), -10 (0.01-0.1): ~1.3K NOPs and ~3K bytes on the table, the cheapest speed there is.
r: the pool below 3 B/NOP is about 100 NOPs of loop work plus the ~1.3K NOPs of compiled-code rewrites (which pay
in bytes too). Use r = 5 B/NOP for space changes now; 30 was too dear: every existing feature but zspan's run, fzgt,
gclr_sg, gzp_dv2, the zacc variants, the cold G thunks and LB4_A7E1's division is under 20 B/NOP.
Built here (gate 60144 POISON=0 = unchanged, live+POISON pass): zspan and zpb_s middle bytes by a DJNZ loop (-228 B,
+19.7 NOPs), zse_l x4 and the pz_ztd/ztu hoist (+37 B, -37.8 NOPs). Net -178 segment code bytes (106554 -> 106376),
-18 NOPs by profile. Biggest remaining removal: the cold G thunks (~4.6K bytes for ~10 NOPs) through one generic
far call; next the 950 bytes of alignment pad before zsm2/fzgt_l/fzl_sql/mzqc/szqx (0 NOPs) and fzgt_l/r (~740 B).
## Cold compiled code rewritten by hand for size, 4 December 2026 (on master 7d23366)
Twelve cold ranges of compiled B7c code (docked screens: chart, market, status, data on a system, hangar, title,
new system, commander checksum, disc save/load) replaced by hand-written Z80 in tools/ovr.d/70_cold.py (rules in
HACKING.md "Cold code rewritten for size"). Cold = under 0.01 executions per gate iteration (cnt.bin of the cf4d049
gate run; the most-run range, TT151/var, peaks at 252 executions in 9937 iterations) and, from replays of all 36
sessions/cov sessions on cf4d049 with PROFCNT, never inside a hot loop: these are UI screens run once per key press
(TT22's 256-system loop is the busiest: ~1000 executions per chart draw, still a few ms). The rewrites are as fast or
faster than the compiled code (profile ticks of the ranges 4.89 -> 4.27 NOPs/iter).
Bytes (Z80 in the range, from the listings; 6502 instructions in brackets), compiled -> hand-written:
  8718-8842 TT146/TT60/TTX69/spc/TT25 (138)   399 -> 336     8842-8968 TT22/TT15/TT126/TT14/TT128 (140)  378 -> 350
  8968-8B8C TT219/gnum/TT208/TT210/TT213 (240) 704 -> 606    8B8C-8C62 TT16/TT103/TT123/TT105/TT23 (107)  261 -> 241
  9383-9465 SOS1/SOLAR/YESNO/RESET/RES2 (103)  321 -> 268    82D1-83DD FLKB/NLIN*/STATUS/plf2 (127)       376 -> 321
  8459-853C HALL/HAS1/LL164/LAUN (109)         325 -> 289    8E2E-8F75 G1/zZ/jmp/pr5/prq/TT151/TT152/TT162/TT163/TT167/var (146) 436 -> 367
  94F1-9597 TITLE (75)                         220 -> 192    9597-95F4 CHECK/JAMESON/TRNME/GTNME (45)     158 -> 131
  8084-8106 DOENTRY (55)                       152 -> 148    97F5-9866 wfile/rfile (52)                   145 -> 116
  Total 1337 6502 instructions: 3875 -> 3365 bytes (2.90 -> 2.52 bytes per 6502 instruction); link.py "code bytes"
  106376 -> 105760 (-616, its size estimate counts each @C/@J as 3). Gate 60135 NOPs/iter POISON=0 (master 60144),
  live+POISON pass. Sessions replayed IDENTICAL (state + both framebuffers, own live masks): pt3 dd1 mk1 px3 kc3 md1
  eq1 pn2 mf1 pm1 ps2 dj1 on the first eight ranges; pt3 dd1 mk1 pn1 px3 kc3 md1 dn1 eq1 pn2 pc1 tr1 pm1 py1 dj1 sv2
  on all twelve.
- Where the bytes went: the compiled code was already tight on these call-heavy screens (2.6-2.9 B/instruction;
  a JSR, LDA #n or STA zp costs the same on both CPUs). The hand versions win on: carry-preserving forms only where the
  callee really reads the carry (TT27/TT68/plf/pr2/NWSTARS/BAY do; x6z's liveness keeps it everywhere through the x4_
  stubs), dropped INC A : DEC A flag materialisation, 16-bit stores (LD (nn),HL for adjacent pairs), H = 0 zero-page
  addressing, pointer walks instead of base+index per byte, LDIR copies (JAMESON, TRNME, GTNME, wfile, rfile, zZ),
  RLC (HL) for ASL A : ROL abs,X (G1), a shared name copier, and tests folded with the branch (YESNO, TT123, TT105).
- Pitfalls met: JR range in long blocks (link.py's @J shortening measures from the nearest L label, which in a long
  override can be far from the site: two backward loops are plain JP, safe only because no split point lies between);
  duplicate local labels across blocks (sjasmplus error); a hand JR past 127 bytes. Calls and jumps that can cross a
  piece boundary must be @C/@J (a plain CALL to a label in another kzpart piece lands in whatever segment is mapped).
- Layout: one intermediate link failed master's planet ASSERT (HIGH(zChi+1)==HIGH(zcu+2) in 30_planet.py: the planet
  piece moved onto a page boundary). The final layout passes; the assert is fragile against any size change elsewhere.
- Not done / next: the rest of B7c (PDESC/BRIEF* 853C-864E, 965D-976B CATS/DELT/SVE, TT137/hyp 8D5A-8E2E, DETOK
  8106-8240), the tactics/launch code in M 7xxx (BELL, TA*, TN*, HF8, PH2: carry and SMC-heavy), the B6 face code
  (fsd*, R_FLARE) and the x4_/j4_ stub block M:20AF-22B6 (576 bytes: JSR to4 : JSR t : JMP to7 per stub; a shared
  CALL helper + @J would save 3 bytes a stub if the helper sits in the stubs' segment). Expect ~15% on call-heavy UI
  code, 25-35% on loop/copy code.


## Data space (branch data, 4 December 2026)
Inventory: every data run of build/out/elite.lst split at its labels and named by the nearest BBC label (the
routines.tsv names), with its readers (code lines naming one of its labels) weighted by cnt.bin, and a read map:
cpce RPROF=file counts memory reads (not M1) per (segment, address); the union of the gate and the 37 sessions/cov
replays gives the bytes ever read (scratch scripts inv3.py / dataA_top.py in the session scratchpad; the method is
easy to redo: inventory rows = lst data runs, reads = RPROF). 41.7K of data in all (with xt, im and the runtime's
tables); 3.5K of it never read in the gate or any cov session. Top items at cf4d049 (bytes, place, gate byte reads
per iteration, bytes read gate / all sessions):
  xt tables zrl/zrh/zxc/zxd (+runtime vars)  1K+   xt     300/it   zxc/zxd only 82 of 256 read (pages &40-&7D, &C0-)
  TKN1 (extended tokens)       2888 seg4   7.9/it  2866/2866  DETOK scans to token X: ~730 bytes a call, 0.011 calls/it
  gzct (f_col cache, ramps 0-8) 1152 seg3  2.9/it   552/1152  derived from LT_P0..8 + LT_HL at link time
  HAZEL &DB00-&DEFF            1024 seg2 111/it     306/342   MV40's QS pages; &DD00/&DE00 read by nobody (copies mzXS/mzYS)
  szqx / szm1t                 1024 each seg6 111, 49/it      speed tables, keep (frontier)
  QQ18 (standard tokens)        960 fix0   1.9/it   849/948
  F_TM (text map), ZEL1 (font)  768 each fix0/fix4             workspace / font
  RUTOK                         644 fix0   0/it     204/204
  mzTL / mzXS (stardust)        512 each seg0 328, 39/it       mzTL = HAZEL &DB00/&DC00 again (duplicate, other segment)
  QSL / QSH                     512 each fix0 133/it           quarter squares 0..511
  fzl_sql/sqh, fzgt_l/r, szilm/szirm, dzllt   256-512 each     speed tables derived from QSL/QSH, n*17, r_lm/r_rm, a formula
  LL21T 256, r_xo/r_jm 512, ylookup 256, LT_P0..8 + LT_RL/RH 594: dead or one cold reader
  alignment pad in segments ~1300 (TKN1 228, B7 &B522 236, LL21T 109, B7 &B7F8 107, szqx 127, ...); fixed holes 605
Savings taken (bf48f65; each gated POISON=0 and live+POISON; the text change also replayed on all cov sessions):
  - leftover-refs gaps stop at the BBC's next label: B4 &BE64-&BF61 (after lv_k2), B6 &BC57-&BD22 (after F_SLV): 458 B
  - HAZEL &DD00/&DE00 not emitted (nobody reads them): 512 B
  - ylookup computed in HL5/PIXEL (LD A,E : RRCA x2 : AND &3E : ADD A,&40, cold): 256 B fixed
  - r_xo/r_jm (no reader), LL21T + its builder LL21I (no caller), LT_P0..8 + LT_RL/RH (gzct is built from them): 1.6K
  - TKN1 not page-offset aligned (compiled (V),Y only); unreferenced code-to-data gaps not emitted (B4 &907D-&90FF,
    131 B before log); emit_gap's DS for covered bytes relative (was to the BBC page offset: up to 255 B, B4 &BE4B)
  - segment data first from &C000, aligned chunks where their pad is least, pads filled with unaligned chunks
    (link_tail _dorder); link lsize counts DS n exactly. Segment padding ~1300 -> ~250 (mzqc 14, zsm2 91, szqx 67,
    zsrec0 58 are left, inside code pieces)
  - fzgt_l/r: glyph lines double the font nibbles in registers (+8 NOPs a line, 2.5 lines/it in the gate): ~740 B
  - fzl_sql/sqh: L_REC reads QSL/QSH at |a+-b| (JP P/NEG, 1.2 calls/it): ~600 B
  - dzllt: LLT = v ASR 1 + v ASR 3 + v ASR 6 computed (~27 NOPs/it): 229 B
  - szilm/szirm: r_lm/r_rm + CPL in szk/szkx (37 masks/it): 512 B
Totals: segment bytes used (end of each segment before its zsid pad, thunks and pads included) 116419 -> 110922
(-5497, of which master 7d23366's -178); fixed data 21951 -> 21038 and fixed holes 605 -> 1518 (-913 usable);
runtime free 437 -> 600. Gate POISON=0 60144 -> 60209 (+65 measured; by annotation fzgt ~20, fzl ~33, dzllt ~27,
szilm ~37 = ~117, the rest relayout); ~2.1K of the savings cost NOPs (~18 B/NOP), ~4.3K cost none.
Tried and backed out: dropping R_SETBUF's unread r_sbh_* entries (B5 &B4C0-&B4C9, &B4CC-&B4D1) and so the BBC star
tables r_s0a..r_s1k (64 B each, ~670 B, never read in gate or sessions): screen difference at gate iter 1662, so
something still depends on them or on the layout there; not found yet.
Left (data):
  - HAZEL &DB00/&DC00 (512 B, seg2) = mzTL (seg0): one copy if MV40/czv and the stardust shared a segment, or mzTL in
    fixed RAM (needs mzqc's page before it: mzqc is code)
  - text: Huffman over TKN1+RUTOK saves ~670 B before the decoder (~120 B) and a token index (TKN1 is scanned in
    flight: 7.9 bytes/it, so the index is needed to keep the gate cost down); QQ18 ~150 B. Hand-written DTEN/ex needed;
    DETOK2 relies on V/Y being preserved across calls, X's exit value is DETOK2's
  - gzct (1152 B): f_col by hand from LT_P (594 B back) and LT_HL: net ~500 B for ~40 NOPs (12 B/NOP)
  - zsm2 (256 B + pad, 6-8 B/NOP); the in-code page pads above (~230 B) by hoisting those tables into data chunks
  - unused parts of page tables: zxc/zxd 174 each, szpt 245 (11 entries read): needs link support for holes
  - small unreferenced BBC bytes in gaps (f_zsv 50, r_bcols 23, KTRAN 17, f_nib 16, r_sbd 14 ...: ~150 B): needs a
    gap-drop list in x6z emit_gap
  - workspace overlap by lifetime (F_HW2, the second disc's spans R_S2*, F_DSX/Y): not looked at

## Hot compiled code by hand, 4 December 2026 (tools/ovr.d/45_hot.py, label prefix h*)
Compiled 6502 ranges that run at least 0.01 times per gate iteration, rewritten as hand Z80 for speed. Measured by
annotation (profile ticks of the code under each range's 6502 labels, override text included, in NOPs/iter; PROF
gate runs, POISON=0) against master e9b5a6c (gate 60214 POISON=0). Bytes: listing bytes of the same code.
Note on the measurement: the compiled code is less wasteful than the 5.4 NOPs per 6502 instruction figure in the
bytes-for-cycles entry suggests: that count took the first label group (up to 10 Z80 instructions) of every
hand-written override as compiled. Without the overrides, compiled code at >= 0.01/iter is 8018 bytes and
1918 NOPs/iter (4.0 NOPs per 6502 instruction executed, CALLs included). Its overhead is mostly INC/DEC flag
pairs, CCF, PUSH AF/POP AF round AND/ORA to keep carry, LD HL,nn : ADD HL,BC for abs,X, and the 6502's own
structure (dispatch chains, indexed copy loops, memory-resident shift loops); the wins below come from the last.
  routine (6502 range)                                   bytes before  after   NOPs/it before  after
  RDKEY (B4 BB71-BB80)                                         22        19          34.5      31.6
  DOKEY..DK4 + BUMP2/REDU2 in line (B4 A496-A54E, 9553-9579)  317       274         104.6      87.0
  MLOOP..FRCE + TT17's flight half and TT102's common case
    in line (B4 A1B3-A1EC, 9E15-9E1E; TT102..TT107 A1EC-A2BA
    left compiled for the other keys)                         350       380         191.3      88.8
  r_disc t7..go (B5d 808C-80BA)                                60        43          72.9      51.5
  TIDY's TIL1 loop as 8 stores (B4 A70A-A715)                  19        26          31.0       7.8
  M% tail: SUNSC + one straight run MA18..MA66 (M 32E1-330F;
    MA77..MA66 331A-3440 left compiled for the rare paths)    443       490         122.2      97.9
  pxpat (M 2FA4-2FC2)                                          41        38          41.9      35.1
  BPRNT tt35 copy (M 7437-7440)                                20        14          13.1       2.9
  step 1 total                                               1272      1284         611.5     402.6
Step 1: -209 NOPs/iter by annotation, +9 segment code bytes (cb.py 101619 -> 101628); gate 60214 -> 60107
POISON=0, live+POISON pass. Found on the way: RDKEY's FILLKL is zfill (10_platform pops the 'RET' override and
puts JP zfill there), the CPC keyboard scan whose state DKS5's zdks depends on: dropping the call stops the gate at
iteration 1 (DKS5 key mismatch).
Step 2 (gate 59965 POISON=0, live+POISON pass; cov sessions dd1 dm4 eq1 cr2 pl1 mk1 replay IDENTICAL):
  routine (6502 range)                                   bytes before  after   NOPs/it before  after
  G_FRAME with gback in line (M 2684-2698; gback's share)      21        24          37.2      32.3
  rp_mul16 / rp_div32 in registers (B5 98B9-9925)             136        94          33.9      15.2
  f_gkeep / f_gback by 16-bit moves (B6 995F-9A2A)            248       150          36.0      25.5
  BPRNT tt38 copy (M 7483-748A; step 1's 7481 start was
    inside 40_logic's TT36 override and did nothing)           18        14           9.3       2.1
  ls_seed (B4 BC1C-BD26): registers, sqrt by binary search,
    8-step divides as a subroutine                            352       259          67.4      33.5
  CHPR printable path (M 2B19-2B78, 2B8A-2BBA)                202       196          55.9      54.7
  step 2 total                                                977       737         239.7     163.3
Segment code bytes after step 2: 101364 (master 101619: -255). Step 1's r_disc override (808C-80BA) overlapped
22_raster3's hand-written 80B8-80FB (it starts one instruction early, at LDA RZ_T0), which therefore fell back to
compiled code: +28.4 NOPs/it (86.9 -> 115.3) not seen in step 1's table; fixed in step 3 (808C-80B8, falling into
it). Call sites inside hand-written ranges keep their 6502 labels where farw.txt has an edge from them (LM_2688,
LB4_A1CA ...), so the segment partitioner still sees those calls; tools/relayout.sh after merging refreshes the rest.
Step 3 (gate 59912 POISON=0, live+POISON pass; cov sessions dd1 dm5 eq2 cr3 md1 sc1 replay IDENTICAL):
  routine (6502 range)                                   bytes before  after   NOPs/it before  after
  r_disc 808C-80B8 falling into 22_raster3's 80B8 override
    (B5d 808C-80FB; master had 808C-80B8 compiled)            135       121         159.8     138.4
  f_cell by rotates and 16-bit operand stores (B6 80C8-80F0)   41        26          16.0      10.0
  HITCH's tests (M 7A09-7A1C)                                  48        23          15.2       7.7
  TAS3 (M 7F5D-7F79)                                           57        54          17.4      15.4
  DASC/TT26 head (M 74CF-74F8)                                 51        47          17.7      15.4
  TIS3 (B4 A766-A785)                                          62        62          18.9      16.7
  step 3 total                                                394       333         245.0     203.6
Found on the way: f_cell's high byte must take the low byte's carry (an AND between them lost it: the frame text
map went wrong at iteration 0).

All three steps against master e9b5a6c (24 ranges; bytes and NOPs of the code under their 6502 labels; the
compiled tails left for rare paths, TT102..TT107 and MA77..MA66, are counted on both sides):
  2591 -> 2319 bytes, 1024.6 -> 718.3 NOPs/iter (-306 by annotation); gate 60214 -> 59912 POISON=0 (-302).
  Segment code bytes (cb.py) 101619 -> 101299 (-320).
  The 869 6502 instructions in these ranges executed 245.5 times/iter in master: 4.17 NOPs per executed 6502
  instruction before, 2.93 after (the rare-path compiled tails included); 2.98 bytes per 6502 instruction before,
  2.67 after.
What is left (compiled code at >= 0.01/iter after step 3): 6332 bytes, 1005 NOPs/iter; at >= 0.1/iter 2435 bytes,
821 NOPs. It is mostly glue now: the frame layer's call chains (ff2/ff5/ff_lin/ff_stars/F_FRAME/f_reset: CALLs and
three far calls to B5), r_disc's tail (pf5, r_dbm, pt, z9: direct LD HL,nn code, already near hand speed),
TIDY/TI3 (MULT12/TIS1/NORM calls), pf_craters/pf_one (calls), TT27/TT50 (text dispatch). Rewriting those by hand
gains about 10-20% of their time, a few NOPs each; the larger costs there are far calls, which a relayout
(tools/relayout.sh, after merging) can move but hand code cannot.

## gB4 part B: compiled B4 9400-9DA7 by hand, 4 December 2026 (tools/ovr.d/57_gB4b.py, labels gb*)
Every compiled range left in B4 9400-9DA7 replaced by hand Z80 (size; TT27/TT50/PL2/CIRCLE's loop also for speed).
Bytes are listing bytes of the code (before: compiled, under the range's 6502 labels; after: the override's lines),
NOPs/iter by annotation (PROF, gate POISON=0) against master 70b3fb0.
  range (routines)                                             bytes before  after   NOPs/it before  after
  9400-9407 DV42/DV41                                                11        11          0.0       0.0
  9579-95BF ARCTAN (no caller left: dead, empty override)        }  931       672         31.6      20.8
  95BF-9809 LASLI/las/GINF/TT24/ee3/ypl/TT62/cmn/cpl/tal/fwl/     }
            csh/plf/TT67-69/TT68/TT73/TT27/TT43/TT51w/ex
  9819-9834 TT50                                                   49        28         12.6       8.4
  9848-9992 EX2/DOEXP/PTCLS/PTCLR/EXS1 (explosion cloud)          480       375          0.0       0.0
  9998-9A15 NWSTARS/WPSHPS/FLFLLS/DET1/SHD/DENGY                  183       149          3.4       3.0
  9B00-9B37 OOPS                                                   85        72          0.0       0.0
  9B4A-9C51 SUNUP/NWSPS/NWSHP/ABORT                               358       287          1.6       0.7
  9C8E-9C99 PL2 (WPLS is an RTS: RET C)                            13         9         11.5       9.5
  9CE1-9CEC PLF3M3/SUN                                             11         8          0.0       0.0
  9CEF-9D6A RTS2/CIRCLE/CIRCLE2/PLL3                              161       118         18.7      15.9
  9D6D-9DA7 WPL1/WP2 (non-space view line list)                    80        70          0.0       0.0
  total (845 6502 instructions, ARCTAN's 31 incl.)               2362      1799         79.4      58.4
Segment code bytes (cb.py) 101299 -> 100653 (-646); gate POISON=0 59912 -> 59899.
2.80 -> 2.13 bytes per 6502 instruction (2.21 leaving out ARCTAN's 31 dropped instructions).
Notes:
- TT27: codes 0-9 keep the 6502's carry through the DEX chain (EX AF,AF' around a CP 10 that sends codes >= 10
  straight to the character tests); BIT QQ17 as BIT 6,(HL); QQ17's bit 6 set/clear as SET/RES on (HL).
- NWSTARS: the carry DORND chains on comes from its caller through pxpat; the QQ11 test must keep it (INC A : DEC A,
  not OR A: OR A changed RAND and the star field at gate iteration 648). SHD falls into DENGY (shield up, energy down).
- ARCTAN's head (9579-9591) and its AR1/ARS1 far thunks were unreachable: the whole routine is dead.
- Call-site labels kept for callw.txt edges: LB4_9790 (TT26), LB4_9822 (TT27), LB4_9D16/9D3F (FMLTU2), LB4_9D5E (BLINE).
- Gate POISON=0 and live+POISON pass; cov sessions cr2 cr3 dn1 eq1 md1 mf1 mk1 mn1 replay IDENTICAL (they cover
  every routine here but the next line's).
- Never reached in the gate or any cov session (checked by eye only): las (LASLI2's non-space laser lines), CIRCLE
  after H_CIRC's QQ11/GFORCE return, WPL1/WP2, TT49w.

## B4 by hand, fork gB4a, 4 December 2026 (tools/ovr.d/57_gB4a.py, local labels cz4*)
Compiled B4 ranges replaced by hand Z80: game loop tail and spawning (TT17afterall .. KILLSHP .. ZINF, msblob, me2,
Ze, DORND, MTT4, TT100 .. mt3), TT102's key dispatch and LABEL_3/HME1/TT107/T95/BAD, FAROF2/MAS4/DEATH, WARP,
FREEZE/DOVOL, TT217, MESS/mes9, OUCH, TIDY. Cold paths written for bytes; TT100's frame path, DORND (0.19/it),
LABEL_3's flight case and TIDY (0.22/it, its copies in line: a shared copy loop cost +20 NOPs/it) for bytes and
cycles. Carry kept exactly wherever a reader exists: DORND reads it, so every path into Ze/ZINF/DORND/GTHG keeps
the 6502's carry (PUSH AF round AND/OR, CCF after CP, SCF where the 6502 CMP left C = 1); TT27 reads it (MESS);
the screen stubs from TT102 get the CMP's carry (SCF); FAROF2 returns it in 6502 polarity. Measured against
master 70b3fb0 (bytes of the code under the range's labels plus its cz4 locals; NOPs/iter by PROF annotation,
gate POISON=0):
  range (6502 instructions)                              bytes before  after   NOPs/it before  after
  9E1E-A1B3 TT17afterall .. mt3 (444)                         1353      1052          42.3     38.7
  A1EC-A2DE TT102 .. BAD (107)                                 312       275           5.4      4.0
  A2E0-A37D FAROF2, MAS4, DEATH (74)                           211       199           0.0      0.0
  A43B-A496 WARP (37)                                          127       106           0.0      0.0
  A54E-A70A FREEZE .. TIDY (202)                               592       502          52.1     48.3
  total (864)                                                 2595      2134          99.8     91.0
  2.99 -> 2.47 bytes per 6502 instruction; link.py code bytes 101299 -> 100752 (-547, its @C/@J estimate);
  gate 59912 -> 59892 POISON=0, live+POISON pass. Sessions replayed IDENTICAL (state + both framebuffers):
  cr2 cr3 dd1 eq1 mk1 kc3 cs2 dn1 (before the TIDY copy change), cr2 dd1 mf1 kc2 (after it).
Found on the way (NOT fixed here, outside this range set): an @C may be a far call through a G/zc thunk, which
loads HL, so a hand routine that takes an argument in HL across @C works only while caller and callee share a
segment. 70_cold.py's czq (STATUS's equipment lines: LD HL,flag : LD A,token : @C czq) broke under this file's
layout (czq landed in another segment: "Fuel Scoops" listed at gate iteration 0, SCREEN differs); the gate and
replays above were run with czq's three call sites rewritten as LD A,(flag) : INC A : DEC A : LD A,token :
JR Z : @C czp2 (patch kept out of this commit). 70_cold's czfn (wfile/rfile, HL and DE arguments) and
10_platform's zsn (PUSH HL first) have the same shape.

## gB4 part C and integration, 4 December 2026 (tools/ovr.d/57_gB4c.py, labels gc*/gk*)
The rest of B4's compiled ranges, and B7's (Meridian), by hand; forks A (57_gB4a) and B (57_gB4b) merged here.
Bytes: before = the compiled code (and BBC tables) under the range's 6502 labels in master 70b3fb0's listing;
after = the override's own listing bytes (inline DB tables included; link expands a far @C to 3-6 bytes).
  range (routines)                                                   bytes before  after   max exec/iter (gate)
  B4 B298-B59D LL72/SPLV/S_SHIP/SHAND (shdj/shdk computed)/LL118..LL129
               CLIP/LL145 (registers: 16-bit HL/DE, quotient by RL E:RL D)/LSCLR   1093    ~700        0.12
  B4 8851-890B HLOIN + TWFL/TWFR: straight into the CPC row (zrl/zrh)          390     133        0.09
  B4 894E-89B2 PIXEL/PX2/PXOFF: H_DOT's test in line, CPC row, two rows by H+-8  220      91        0.01
  B4 8B5D-8CD1 ECBLB/SPBLB (bitmaps as row pairs, CPC rows 232-239), MSBAR
               (rows 241-245), TTX66/BOX/BOS*, CLYNS head                       500     328        0.11
  B4 8CF2-8CFA CLYNS tail                                                        10       8        0.00
  B4 B901-BA44 PLUT (sign list; one swap routine), LQ/LOOK1/SIGHT, TT66        491     349        0.00
  B4 AE99-AEB0, AB92-ABBD, A7BF-A7E1, A8E6-A8F8, BC05-BC16, BB5F-BB71,
     BB80-BBC3 (LL9 tail, EE51 caller, SHPPT, LL9F/LL9B, ls_fix, ZEKTRAN,
     ECMOF/SFRMIS/EXNO2/EXNO3/EXNO)                                             288     256        0.11
  B7 B997-BA01 pf_beach/pf_gc/pf_one/pf_craters/pf_size + pfs_c                126      97        0.59
  B7 B605-B7F8 k_pre/k_settle/zone: SMC operands -> five words (k_setbuf7's
               OB7_ names alias gc_kdl/gc_kdr), spans straight into the CPC row  730     526        0 (cov only)
63_data's two ylookup sites (886D, 895E) are inside the HLOIN/PIXEL overrides now.
Totals for the three files against 70b3fb0: link.py code bytes 101299 -> 98794 (-2505: A -547, B -646, C ~-1312),
data bytes 25345 -> 25269 (-76: shdj/shdk, TWFL/TWFR, ECBT/SPBT, dmscol/dmsmask, sightcol, pfs_c as code or gone).
Gate POISON=0 59912 -> 59875 (master's later relayout not included), live+POISON pass. cov sessions dj1 cr2 dd1
eq2 dm5 sv2 pm1 py1 kc3 dn1 cr3 eq1 md1 mk1 mf1 cs2 replay IDENTICAL on the merged build (coverage of each range
from PROFCNT replays of all cov sessions on 70b3fb0: every range above runs in several of them).
What is left compiled in B4/B7: single instructions between overrides (B4 8915 JSR MU8K : BRA, 8929 RTS, AB74,
AE93, BB4C) where an override saves nothing.
Lessons (both cost a failing replay set):
- An @C may become a far call through a thunk that loads HL: never pass an argument in HL across @C, even to a
  local routine (link may split the override and kzpart put the pieces in different segments). PLUT's swap routine
  and CLIP's LL120/LL123 took HL: the gate passed (same segment) and 9 of 10 sessions failed. 70_cold's czq had
  the same shape (fork A's fix applied here: flags tested in line); czfn is kept in wfile's piece by making the
  @J before it a non-split point (one space: '@J  ' with two spaces is a split point).
- zacc_set<m>/zacc_clr<m> clobber HL: compute the screen pointer after the call (MSBAR looped for ever).
- DORND's carry: the EE51 caller (AB92) reaches DORND with the 6502's carry (EE51's exit; the CPY #6 before each
  later call): CP 6 : CCF, and EX AF,AF' round the pointer arithmetic. TT27 (TT66, CLYNS) and NWSTARS (LQ, via
  SIGHT) read the carry too: LD A,0 not XOR A, INC A : DEC A not OR A, CCF after CP where the 6502 CMP's C flows on.
- 57_gB4c.py's _O honours GBSKIP=start,start,... (hex 6502 starts) to leave blocks out: how the failures above were
  bisected (scratch var.sh: freeze the tree, link with GBSKIP, replay one session for N iterations).
## Hand-written code for size: far-call thunks, dead code, cold rewrites (4 December 2026, branch of e9b5a6c)
All by hand (no compiled code reinstated). Bytes by cb.py "code bytes" deltas (lsize estimates) unless marked seg (the
linked segments' ends, thunks included) or rt (runtime, fixed RAM); NOPs by annotation (gate counts, cnt.bin, times the
cycle change) and by the gate total.
| change | bytes | NOPs/iter | how measured |
|---|---|---|---|
| G<s>_<t> far-call thunks: LD HL,t : JR to a tail shared per (segment, target segment) (PUSH HL : LD HL,zret<s> : EX (SP),HL : JP zfN<k>), 5 bytes not 10; busy ones (farw weight >= ZGHOT 0.1 calls/iter) keep the 10-byte form; only thunks something calls are made (29 had no caller) | -2562 seg (570 x 10 -> 5 x 10 + 536 x 5 + 51 tails x 8) | +8 (gate, same layout, 60144 -> 60152); +9 a cold call | seg ends, gate |
| zacc_set/clr<m>: one variant (through zacc_tsb/trb) for every segment | -80 rt | ~1.5 (ratio agent's count) | runtime free 656 -> 736 |
| dead: F_INIT (B6 &B858, no caller); lz_next/lz_off (stardust, no caller) | -144, -13 | 0 | cb.py |
| MVS5 (HAL5 only; 0 in the gate): one body for ships and planet (lzvs/lzvb test TYPE), one shared ADD (lzvadd) | ~-290 | 0 | cb.py |
| MVEIT's four QQ11 <> 0 MVS5 copies (the leftovers pair, charts in flight; 0 in the gate) call the out-of-line MVS5 (@C LM_3E62, IX IY BC DE kept) | -1112 | 0 | cb.py; mf1 replay identical |
| NORM depths 2-6 (0 in the gate): one dzSQT copy in a loop | ~-190 | 0 | cb.py |
| f_sight's dirty-extent scan (fzsx/fzsy, 0.009/iter): one counted loop for both buffers, no per-group OR pass or handlers | -347 | ~2.7 | cb.py, annotation |
| DIALS: changed bars drawn by two shared tails (czdl6, czdlE1) | -133 | ~0.4 | cb.py, annotation |
| gclr (dashboard text clear) counted loop; gzp_dv2 counted (PUSH BC, DJNZ); LL5 (LB4_A7E1) four steps a CALL x2 | -234 | ~3.8 + 1 + 0.3 | cb.py, ratio agent's counts |
| RRL1 glyph rows 1-6 in a loop (IXH) | -209 | ~9 | cb.py, annotation (0.29 calls/iter x 32) |
| XX16 transpose: one copy (bzxt16) for LB4_A992 and LB4_AE96 | -31 | ~0.9 | cb.py |
| planet zkCvi/zkCvd: LD HL,zcu+1 / INC HL (no same-page assertion: a relayout broke it) | +2 | ~1 | cb.py |
Totals, merged with master 70b3fb0 against 70b3fb0 itself: segment content 110858 -> 105775 (-5083), fixed data
21107 -> 21057 (-50), runtime free 656 -> 688 (+32): -5165 bytes. Gate POISON=0 59912 -> 59939 (+27), live+POISON
pass. (Before that merge, on e9b5a6c: 60214 -> 60232.) (A duplicate LL21I entry in
99_dead.py, AA61-AA74 after 63_data's AA61-AB74, briefly brought LL21T's 256 bytes back into fixed data: removed.)
Sessions replayed identical on the build (state and both framebuffers, their live masks): mf1, kc2, dm4, sv1, md1, cr2.
With PROFCNT, mf1/kc2/dm4 run every rewritten path: MVS5 (HAL5 and the QQ11 <> 0 calls; mf1 19845 calls, 5371 of them
the planet's half steps), NORM's looped depths (dzqk2: 543-2382, so not dead), fzsx_c, both DIALS tails, LL5, gzp_dv2,
gclr, RRL1's loop and the shared transpose.
Left (hand-written, found, not taken):
  - r_dq's general boundary path (22_raster3 rzld/rze0-3/rzR1-3/rzf/rzq/rzp, ~2K, 0 in the gate): rze1-3 and rzR1-2
    are one template per boundary index (rzN+j, rzO+j, rzc0/rzc1 by parity): a loop over j saves ~200 B; needs a
    session that reaches it (none checked)
  - hzp_clA/hzp_clB (60_frame, 0.003/iter): the same 46-byte clipped-edge set-up twice, differing in the table base;
    IYH/stack juggling makes a shared form fiddly (~80 B)
  - DVIDT's 16 unrolled steps (0.22/iter): a loop costs ~14 NOPs for ~120 B (8.6 B/NOP: worth it at r = 5);
    whether its first 8 steps are dead (A < |Q| at every caller) is unproven
  - stq_mp (147 B of per-slot SMC stores, mode switch 0.0003/iter) and the per-dial colour/compare blocks of DIALS
  - the disc RTX (815 B) is already plain; its zcat/zsave loops could share the 16-byte entry walk (~40 B)


## B7c and B5d finished by hand, 4 December 2026 (tools/ovr.d/70_cold.py, on master 70b3fb0)
Every compiled range left in B7c (cold UI: charts, hyperspace, equip, market lines, missions, DETOK, disc menu, title)
and B5d (the disc window: r_disc tail, the row replot, K mode) is now hand-written. A check (walk
the items, skip overrides): no compiled 6502 instruction remains in either map. ovr.py's fnb override (B5d 8D3B-8D51)
moved inside the new 8C3F-8D58 override. Bytes are Z80 under the 6502 labels of each range (listing; piece starts
from the '; @ovr' markers, far-call thunks excluded); NOPs/iter from PROF runs of the POISON=0 gate, base = 70b3fb0.
  range (6502 routines)                                         6502 ins  bytes before after  NOPs/it before after
  B7c 8C62-8E29 TT182/TT81/TT111/readdistnce/dockEd/hyp/TTX111/wW   232        665    532       17.2   14.8
  B7c 8F75-915D TT154/hyp1/GVL/GTHG/ptg/MJP/TT18/TT110/SUNLAU/
                LCASH/MCASH/GCASH/bay                               221        645    493        0.5    0.4
  B7c 915D-9367 EQSHP (et0..et11 cascade)/dn/eq/prx/qv/hm/refund    238        630    574        0.1    0.1
  B7c 95F4-9645 MT26 (line input)                                    38        104     96        0      0
  B7c 964A-976B FILEPR/ZERO/CATS/DELT/SVE/loading/SV1/SVEX          124        344    311        0.8    0.4
  B7c 976D-97A6 GTDRV/LOD/LOR/ELT2F                                  26         67     66        0      0
  B7c 8106-8138 MT27/MT28/DETOK3/DETOK/DTEN                          31         60     34        0.2    0.2
  B7c 8148-8291 DTL2/DTEX/DETOK2/DT8/DTS/DT3/DTM/DT7/DT6/MT1..MT19/
                VOWEL                                               166        473    338        3.7    2.6
  B7c 853C-8687 PDESC/PD*/BRIEF*/DEBRIEF*/BRIS/PAUSE/MT23/MT29/PAS1/
                PAUSE2/ping                                         145        452    364        0.6    0.5
  B7c 9465-94F1 TT170/DEATH2/BR1/QU5/BAY/DFAULT                      62        182    162        0.2    0.1
  B7c 83DD-8435 HME2..HME6                                           37        115    107        0      0
  B7c 9866-9886 DKS3                                                 16         53     35        0      0
  B7c 8028-805E (RTS) getzp                                          26         47     29        0      0
  B7c 86AD-86EB SCALEY/tnpr/kg/DOXC/DOYC/TRADEMODE                   32         92     83        0.4    0.3
  B5d 80FB-814D pf5/plain/s1/s2/alla/tail                            31         95     78       18.6   18.6
  B5d 8150-815B r_dbm                                                 4         15     11       16.8   12.8
  B5d 81CD-81E2 pt/m0 (r_bdn cleared by LDDR)                         9         30     29       22.4   18.5
  B5d 8232-8242 z9 (+ r_dstars in line: 814D's 13.9 -> 0.8)           6         19     24       36.1   30.6
  B5d 8C3F-8D58 r7_crep/rep/r7_rowrep/fnb                           113        333    262       22.6   18.4
  B5d 8DB0-8DE5 krow/kp/r_kd3/r_kd1                                  20         62     59        0      0
  B5d 8EF7-8F2F k_commit/k_kill/k_clear (LDIR)                       25         67     59        1.1    0.5
  total                                                            1602       4550   3746      141.2  118.6
Bytes per 6502 instruction 2.84 -> 2.34 (-804 bytes); -22.6 NOPs/iter by annotation; gate 59912 -> 59905 POISON=0,
live+POISON pass. link.py "code bytes" (cb.py) 101299 -> 100336 (-963; it counts each @C/@J as 3).
Sessions replayed IDENTICAL (state + both framebuffers, own live masks): dd1 eq1 eq2 dm4 on a first build (8C62-9367
and the disc menu); on the full build pm1 px1 dd1 mk1 kc3 pt3 md1 pc1 pn1 tr1 pb1 dj1 eq1 sv2 dm5 py1 (16 sessions).
- Method as in "Cold B7c screens by hand"; live.py's live_in of each callee (x4_ stubs resolved to their targets) decides
  where the carry must be kept: DORND reads it (ROL), so it is exact on every path that can reach DORND (TT18, TT110,
  hyp1/GVL, the mission fly-by into LL9B); TT66, CLYNS, CHPR, DASC, getzp do not read it. RTS live_out (callers) too:
  hyR (8FD8) needs only Y. 6502 CMP-equal paths leave the carry set: SCF where DETOK (carry passthrough) follows.
- DETOK keeps Y and V as PUSH DE / PUSH HL and the caller's A as PUSH AF (H on the way out); DTL2 keeps the last
  character's carry in AF' across its pointer arithmetic to DTEX. The MT jump table (JMTB, DW of code labels: link
  makes them thunks when far) is called through JP (HL), not DTM's self-modified CALL.
- B5d: OB5d_81D7, OB5d_8DC3 and OB5d_8DCB are operand slots other code patches (high byte at +1): written as
  'DB 0x21 / OB5d_xxxx: / DW base' (an 'X EQU $+1' line is indented by the override emitter and fails to assemble).
  r7_crep drops its own R_PRCWB = 0 and DYZ >= DYA test: its one caller (20_raster's r_disc head) does both first.
- Pitfalls: the QU5 hook (link_tail.py hk: LB7c_948B, the harness arms the commander patch there) must stay a label;
  a long override's @J is shortened to JR from the previous link's label distances, which can be stale (one hand
  JP instead); duplicate local labels (czqv1) across blocks.
- What is left in my maps: nothing compiled. Further gains would come from sharing code between the hand blocks
  (several screens repeat LD A,n : LD (XC),A : @C DETOK sequences) or from moving the disc/menu code to an overlay.

## B6 / B5 / A compiled code by hand, 4 December 2026 (64_gB6A.py, 65_gB6B5.py, 66_gB6S.py, 67_gB6F.py; prefixes gba gbr gbs gbf)
Every compiled range left in the frame layer (B6), the shared raster (B5) and the polygon window (A) replaced by
hand-written Z80 (three of the four files written by parallel agents on branches gB6_A, gB6_B5, gB6_S, merged here).
Nothing compiled is left in B6 or A; in B5 only R_INIT's final RTS (BE3A: an override ending at BE3B would make
x6z skip the 9925 block, which follows in the source at a lower address). Bytes from the listings (code under each
range's 6502 labels; override text by its '; @ovr' marker), NOPs/iter by annotation from PROF gate runs, POISON=0,
against 70b3fb0 (gate 59912).
  B6 frame layer, hot/warm (67_gB6F)                       bytes before  after   NOPs/it before  after
  f_setcol / f_line8 (8E41-8E6E)                                59        37           2.31      1.65
  f_lines, f_sort, f_ships (8E73-8F37)                         287       226          24.03     19.16
  f_ship to the face loop (8FC7-9026)                          131       103          20.56     17.17
  f_proj0 / f_proj (9857-9892)                                  77        65          13.78     12.15
  fsh_done, f_item, f_itemv, f_fins, ffi8 (90AC-921E, with
    61_frame2's 920A T_POLY call)                              586       334          23.28     14.97
  f_tchs, f_char1, f_eor (80F7-81B3)                           234       211           4.53      4.23
  f_tmclr / f_tmst / f_tmget (81C1-81CF; f_cell's slots)        17        15           3.41      1.70
  f_mark (81D1-8259)                                           158       150           5.70      3.96
  f_delchar0, f_clrtext0, f_direct0 (8260-8305)                208       156           4.60      3.74
  f_enter (878C-8837, with 61_frame2's head)                   236       176           8.65      6.24
  F_CHAR..F_DIRECT, f_poly2, fpo_ld, f_enter2, f_sync,
    f_dflush, fdl0 (AC09-AD66, with ACA5/ACDB)                 502       422          21.84     16.93
  f_drule, f_b0new, f_unstar (AD71-AE5C)                       321       227          17.10     11.75
  f_dots, f_lasers (92C2-9350)                                 221       161           2.24      2.01
  F_LINE, F_CLOUD, F_SHPPT (9A5C-9AE8)                         221       172           1.00      0.85
  f_behind / f_bdisc (96E8-9795)                               243       144          17.80      4.87
  F_FRAME glue (84C4, 85E7, 85ED, 8612, 8627, 875D; the
    flip wait excluded)                                        116       108          68.72     61.15
  total 67_gB6F (1139 6502 instructions)                      3617      2707         239.6     182.5
  B6 cold (66_gB6S): R_FLARE + fsd0 1261 -> 947, f_slot 192 -> 157, F_DSTAR 56 -> 50, hback rest 147 -> 128,
    F_HANGAR/F_HANG0 46 -> 34, f_hback 18 -> 15, f_winding/f_smul (f_abs16 dead after f_behind) 198 -> ~86,
    F_PDOT 76 -> 55, F_GUN/F_BOMB 74 -> 49, F_INIT empty (no caller; master's 99_dead too): 2187 -> ~1520
  B5 (65_gB6B5): R_DISC2 (BABB-BDF1, its old patching head taken in; four base words copied per call instead of 20
    patched operands) 1209 -> 950, R_RESETBUF 140 -> 83, R_INIT 95 -> 73, rl_mdq/rl_mdqa/rl_long 201 -> 131,
    R_DOT + r_pclip + r_pm + r_dotg 230 -> 138, r_div8 47 -> 35, r_smx 40 -> 36, R_SPAN 35 -> 28, r_bcols 26 -> 25,
    r_dp1 8 -> 8, B5DF 23 -> 20: 2054 -> 1527, 39.5 -> 28.7 NOPs/it
  A (64_gB6A): r7_go8s 129 -> 76, r7_e16 443 -> 295, xok/r7_esgen/R_LINE/rl_gen 2111 -> 1151, rl_lpat 5 -> 0,
    rl_line 152 -> 132: 2840 -> 1654, 75.0 -> 48.7 NOPs/it (SMC gone from A; rl_lstart/rl_lswap dead)
Totals: about 10.7K of listing bytes -> 7.4K (B6 hot ~2.4, B6 cold ~2.0, B5 ~2.6, A ~1.8 bytes per 6502 instruction,
against ~3.1 compiled); cb.py code bytes 101299 -> 97654 on 70b3fb0 (-3645), 98626 -> 95099 after merging master
70c83ba (-3527). By annotation about -95 NOPs/iter (B6 -57, B5 -11, A -26). Gate POISON=0 59939 after the merge,
59875 after tools/relayout.sh (callw.txt refreshed: the rewrites dropped call-site labels); live+POISON pass both.
Sessions replayed IDENTICAL (own live masks): B6 + B6-cold build: tr1 dd1 md1 eq1 sv2 mk1 pt3 kc3 dj1 pn2 sc1 dm5 cr2
px3; final merged build (with A, B5, master): sv1 sc1 mn2 cr2 tr1 dd1 cs2 pm1 (plus each fork's own on its branch).
Not run by any session or the gate: F_DSTAR, R_INIT (checked by reading).
Pitfalls found:
  - x6z OPFIX/IMMFIX remap operands of compiled instructions: f_behind's F_PLZH/F_PLZL are &18FD/&18FE (61_frame2),
    not B6 84A2/84A3; R_DISC2/r_smx read R_NDISCR through the relocated _NDR page (20_raster). The gate passed with
    the wrong F_PLZ (planet always behind there); session tr1 caught it (a ship hidden behind the planet).
  - zacc_set<m>/zacc_clr<m> keep A, F, BC, DE but clobber HL.
  - an unconditional @J written with one space ('@J X') is neither a link.py split point nor a kzpart unit end; write
    '@J  X' (units otherwise grow past KZLIM: NO ROOM).
  - O labels for operand slots in hand text: 'DB opcode / Oxx_yyyy: / DW operand' (an indented 'EQU $+1' line does
    not assemble); f_cell's 16-bit stores into f_tmst/f_tmld, F_HANGAR's into ff_lin's CALL, f_reset's into ff_stars.

## Data grind gD2, 4 December 2026 (branch of ea8cb9a: tools/ovr.d/63_data.py, 40_logic, 50_b4, 11_disc; x6z/link)
Read map: cpce RPROF union of the gate and all 36 sessions/cov replays on the ea8cb9a build (scratch gD2/rmap.py:
lst data runs split at labels; 2,120 bytes never read, mostly blueprints/face lists of ships no session meets and
the second disc's spans R_S2*), a write map (cpce WPROF, gate's first 60 s), and a label-use check of every range
dropped.  Base: cb.py 94136 + 25345 = 119481; link: fixed data 20981, segments 101390 (sum of "fixed data .. segs"),
fixed holes 1575, runtime free 802; gate POISON=0 59854.

| item | how | cb.py bytes | other |
|---|---|---|---|
| star records r_s0y..r_s1b, r_s1k, r_s0k (B5 run-page tails, 11 x 64 + 2 x 48) and r_sbh_* (&B4C2-&B4D1) | DROP | -776 | fixed |
| HAZEL &DB00/&DC00 (MV40/czv4's products) | read mzTL instead; mzqc+mzTL now one page-aligned fixed XDATA chunk | -512 (data -512; code -770, data +770) | segments -1280, fixed +768 |
| F_SR's tail emitted twice (B6 &B8AE-&B8E9) | DROP | -60 | |
| zbuf (disc sector buffer, 512, RTX) | EQU F_HW/F_HW2 (dead in direct mode: f_enter2 zeroes f_hwr/f_hw2r) | 0 (RTX not in cb.py) | segment -512 |
| FC_DETTAB's eleven empty detail lists | one kept, LALIAS | -20 | |
| unread BBC bytes: f_zsv 50, r_ov tail 25, pads 23+13+13+12+12+11+11+9+4+4+4+3+2, KTRAN 17, f_nib 16, r_sbh_bdx1/2/bdn 10, SPMASK 12, PXCL 8, otab 6, msbpars 5, TWOS 4, TENS 4, l7_off 3, lv_defh 3, f_cxh 3 | DROP | -257 | |
| total | | 117848 (-1633) | segments 99650 (-1740), fixed data 20228 (-753), fixed holes 2328, runtime free 2318 |

Total footprint (segments + fixed data) 122371 -> 119878 (-2493).  Gate POISON=0 59854 -> 59843 (no cost).

With the two forks merged (text tokens -776, "Text tokens compressed (gD2)"; speed tables gzct/zsm2 -704 for +37
NOPs, "Speed tables (gD2)") and master f12c7df merged (73_gD2qq cuts master's hand-written TT27 override at 97DA,
since its ex/TT51/TT50 read the plain QQ18): against master f12c7df (cb.py 89768 + 25269 = 115037, segments 96480,
fixed data 20984, holes 1572, runtime free 946, gate 59801):
  cb.py 90843 + 21114 = 111957 (-3080); segments 94988 (-1492); fixed data 18926 (-2058); footprint 113914 (-3550);
  fixed holes 3630 (1920 of it the low area above the runtime), runtime free 2482; gate POISON=0 59827 (+26),
  live+POISON pass; all 36 sessions/cov replays IDENTICAL on the merged build.

A third latent layout bug found on the way (also fixed on master meanwhile for czq/czfn): 70_cold passed arguments
in HL through @C (czq, czfn, czqq2), and a far call's thunk loads HL with the target; when a relayout split the
pieces the status screen listed equipment the commander lacked (cr2 at iteration 0) or skipped a key read (cr2
iteration 23).  czqq2 now takes its source in BC.  Checker: scratch gD2/hlchk2.py (hand-written @C/@J targets that
read HL before writing it).

New link support: DROP(mp,a,b) (x6z GAPDROP: BBC bytes, SKIP workspace or data items, never emitted, labels
included, so a use left anywhere fails the assembly; an empty override O() keeps the label: r_sbh_bdx0 &B2EF,
read by 20_raster, came out at a random address that way, gate iteration 64); XDATA (an override's own data chunk,
fixed when no L/O label uses it); LALIAS (a label's uses become another's); XASSERT (assembler ASSERTs from ovr.d).

Why the first data round's star-table drop failed (iteration 1662 then, iteration 0 here): two latent layout bugs,
neither in the dropped bytes, both shown by any change of the fixed layout:
1. a zero-size chunk placed at a real chunk's address and emitted after it: DS st-$ went negative, sjasmplus moved $
   back but kept writing the binary forward, so the following fixed data (UNIV, LM_3808, ...) sat 5 bytes off its
   labels.  Now: zero-size chunks sort first, and link_tail fails on "Negative BLOCK".
2. R_S2R0 (B5d &8F40) and R_S2R1 (B5 &BF40) were unaligned chunks, but R_SETBUF patches only their users' high
   byte, so the two must share a low byte: they did by luck (both xx00).  Now aligned, and asserted with R_S2L0/L1.

Looked at and left:
- vertex lists shared by Cobra Mk III/_P (168), Python/_P (66), asteroid/rock hermit (54): 288 bytes, but vertices
  are inline after the header (XX0+20) and XX0 has ~20 readers (LL9, F_GUN, ...), and cpce compares ZP pointers into
  the blueprints by BBC offset: not worth it here.  Edges/faces are already shared (negative offsets).
- FC_*_F: no identical tables, overlap packing would save 16 bytes.
- zxc/zxd: every page is a possible zxl pointer target in some layout (fixed RAM at &02-&3F and &80-&BE), so their
  "unused" entries are layout-dependent: no holes.
- workspace by lifetime: only direct-mode-only buffer is zbuf (done).  Buffer 1's raster state and F_HW/F_HW2 are
  dead in direct mode, nothing else docked-only needs room; STLZV/mzqc caches persist across docking (tags emptied
  only by BEGIN).
- R_S2L0/L1/R0/R1 (768) never read in any session or the gate (no two-disc frame), but they are the game's.
- szpt (22_raster3, 256 bytes, 11 entries read): indexed by BDN (0..3, &40) and NDN (0..4); either a test in line
  (LD A,D : AND &47 : CP 3, twice: +5 NOPs and +7 bytes per szg call) or code/data in its unread offsets; not done.
- small 2-byte entries inside B7 tables (pis_t-like, B7 &B52F-&B57E) never read, but indexed: not droppable alone.
## Speed tables (gD2), 4 December 2026 (branch of ea8cb9a: gate 59,854 POISON=0)
CPC-only speed tables that copy or can be derived from BBC data; bytes = segment bytes used (end of each segment
before its zsid pad) + fixed data, from the link's elite.lst / link.log; NOPs by annotation (PROF ticks / 4, gate)
and by the POISON=0 gate total.
| item | before | after | bytes | NOPs/it |
|---|---|---|---|---|
| gzct (f_col's finished results for ramps 0-8, 9 x 32 x 4) | 1152 B table in seg 6 | ramps back in CPC form (576 B at LT_P0's place, B6 &A848) + LT_HL0..3 put in index order (68 B, same bytes) + f_col in line twice (+74 B) | ~ -500 | +47 (f_ship's face path 71 -> 118 at 0.735 faces/it) |
| zsm2 + star records + star-writer variables | data inside the B5 &B800 code piece: ALIGN 256 (44 B) and DS to zsrec0's &40 (58 B) | four XDATA chunks (link.py, below): pads filled by the link | ~ -100 | 0 |
| total | segments 101834, fixed data 20981, holes 1575 | segments 100445, fixed data 21666, holes 890 | -704 (cb.py 119481 -> 118774) | gate 59854 -> 59891 (+37) |
- f_col now: entry = LB6_A848 + 64 ramp + 2 level; byte 0 = (c-6) << 4 | (a+1), byte 1 = LOW(Q + 4b) where a, b, c are the
  BBC ramp word's three HL indices (a 0..14, b 1..16, c 6..16 in the data: checked at link time); Q = LT_HL0..3
  interleaved, Q[4i+r] = HL_r[i], LOW(LB6_A804) = 4 (ALIGNCHK forces the chunk's BBC page offset).  Pointers into
  Q come from the nibbles with AND/ADD A,A/RRCA; each row is LD A,(BC) / XOR (HL) / AND &F0 / EX DE,HL / XOR (HL) /
  EX DE,HL / LD (row),A with B = D = H = HIGH Q.  The hangar's generic f_col (LB6_9249, its own packed words) reads
  the interleaved Q too (4i + r offsets).
- Checked: gate POISON=0 59891 and live+POISON pass; all 36 sessions/cov replays IDENTICAL on this build (the hangar's
  f_col tables are read in 32 of them, Q in all).
- Pitfall: the first version shared one subroutine between f_ship's face loop and LB6_922F through @C: the
  partitioner put it in another segment and the far call clobbered HL (the entry pointer): screen difference at gate
  iteration 1295.  Pass nothing in HL across an @C.
- link.py XDATA: an override may add CPC-only data chunks, XDATA.append((addr, lines, force)), map X, labels
  LX_nnnn (the user scans in link.py and kzpart see only [LO]<map>_nnnn labels: map X was added to both); addr's low
  byte is the page offset kept when aligned (addr & 255 == 0, size >= 200, or force).  zsm2 is LX_0100, zsrec0
  LX_0240 (offset &40, force), zsrec1 LX_0300, zsp_r..zsw_z LX_0401..LX_0406.  (The records went to fixed RAM: the
  star code's pieces that load their addresses sit in more than one segment.)
- Looked at and left: szm1t (4 x 256: page 0 equals r_lm; reversing the page order with a CPL in szw_1 would let
  r_lm be its last page, -256 B for ~35 NOPs, but the pages must then sit right below r_lm, whose page before is
  R_S2L1's); dzs2t (128 B, x DIV 10, 2 calls/it: computing it costs ~30 NOPs); dzSQT (192 B, NORM's sqrt guess);
  szqx/szyp (row base helpers, hot); szpt and zxc/zxd (holes inside page tables: needs link support, the data
  round's item); mzTL/mzXS and mzqc's pad (40_logic, the HAZEL item of the data round).
## Text tokens compressed (gD2), 4 December 2026 (tools/ovr.d/72_gD2text.py, 73_gD2qq.py; prefixes zh, zq, czdk, czqx)
TKN1 + RUTOK (the extended tokens, DETOK / DETOK3) and QQ18 (the standard tokens, ex) are canonical Huffman streams
built at link time from the BBC bytes, read by hand-written decoders: zhsym (DETOK's segment) and zqsym (ex's, B4).
Per stream: the rarest characters (seen <= 6 / 4 times) go as an escape symbol + 8 bits; groups of 4 tokens start
on a byte boundary and a 1-byte length per group indexes them (DETOK adds i DIV 4 lengths, then decodes i MOD 4
tokens to skip; TKN1's two groups of 256+ bytes get their 256 back by a compare on the group number); per code
length one (cnt, cnt+base) byte pair, the first unused lengths read straight in.  Both tables check themselves at
link time (every token decoded back).  Exits as before: DETOK keeps V/Y (stacked), X = 0 for an empty token or
DETOK2's, the carry through AF'; ex prints the token's first character always (QQ18 tokens 128/147/148 are empty:
the 6502 prints '#' and runs on into the next token, coded as such), a stored &23 is character 0 (so QQ18 has its
own terminator symbol), each TT27 gets the 6502's flags (ex's entry ones, then the last TT27's: TT27's digit
printers read the carry), exit A = 0, Z, carry/X from the last TT27; Y and V are the decoder's (V already differed).
                                       bytes before   after
  TKN1 (B7c 99B7-A4FE, segment)               2888    2685 stream (TKN1 2231 + RUTOK 454), 70 group lengths,
  RUTOK (HZ D7B5-DA38, fixed; 29 B junk)       644      101 table (7 count pairs + 87 symbols), zhsym + DETOK head
  QQ18 (HZ D371-D730, fixed) + QQ18IX (20)     980     730 stream, 37 lengths, 56 table, zqsym + ex
  ex (B4 97DA-9847, compiled + TT51 scan)  replaced by hand (73_gD2qq)
  cb.py code + data: 94136 + 25345 = 119481 -> 97872 + 20833 = 118705 (-776); fixed data 20981 -> 19398 (QQ18 and
  RUTOK left the HZ chunk; holes 1575 -> 3158, free for other fixed data).
NOPs: gate POISON=0 59854 -> 59835 (live+POISON pass). By annotation (PROF from flight iteration 100 on) DETOK+ex
1.3 -> 2.9 NOPs/it before the min-length shortcut (TT27 tokens in flight; DETOK ~0).  Over the whole gate run,
docked screens included, the text code costs ~115 NOPs per iteration-equivalent instead of ~69 (about +0.45 s of
emulated time over the gate's docked phase: printing a screen of tokens is slower, not visibly).
Also fixed: 70_cold's status screen passed a flag address in HL to czq through @C (a far call's thunk clobbers HL);
with this layout the calls went far and status printed "Fuel Scoops" uncommanded.  They are plain CALLs now.
Left: one shared tree for all three tables would drop zqsym (~50 B) but binds DETOK's and ex's segments; groups of
2 for QQ18 cost +50 B for a ~30% faster ex (_QGB in 73_gD2qq).
Sessions: all 36 sessions/cov (s36f has no files) replayed IDENTICAL on the final build.
## M by hand, 4 December 2026 (tools/ovr.d/72_gM.py, label prefix gm)
Every compiled range left in map M (8365 bytes, 2821 6502 instructions at 70b3fb0; 10 ranges were already partly
hand-written by 40_logic/43_logic4/45_hot) replaced by hand-written Z80: tactics and missiles (TACTICS, TA*, TN*,
HITCH's sum, FRS1/FRMIS/ANGRY, SFS1, SESCP), the escape pod, the docking computer (DOCKIT tail, PH1/2/3, VCSUB/TAS1,
TAS4/6/7, DCS1), hyperspace rings (HFS1/2), stardust (STARS2, STARS6, STARS1's slow tails, FLIP), the main-loop tails
(MA77..MA66, ISDK/scoop, laser hits/BURN, MAC1 bounty, SPIN, BOMB), BLINE, the quarter-square multiplies (MULTS,
MULTU/MU11, FMLTU2, MULT12, MUT1, TIS1), number and buffered text (BPRNT/TT11/TT37, TT26's DA path), NOISE, the
frame/raster bank trampolines and hooks (T_*, tk_*, G_*, H_*, gback, RR4), NEWBRK, and the bank stubs (STUBS7/STUBS4,
to4/to7: LD HL,&F4 : LD (HL),n keeps A and F). JAMESON's and TT170's STUBS7 entries, mlqh, and two orphan RTSs
(2BFF, 2F9E) had no caller left: not emitted (99_dead.py). Bytes (listing, code under each range, far-call expansions
included; 6502 instructions in brackets), compiled -> hand:
  7599-78A9 BELL/ESCAPE/TACTICS/DOCKIT (375) 1138 -> 960    7A1C-7CB2 HITCH tail/FRS1/SFS1/HFS/STARS2 (327) 978 -> 837
  3C80-3DD2 STARS6/MAS1/MAS2/MAS3 (155)       542 -> 447    209D-22B6 STUBS4 (179)                      537 -> 537
  78AD-7A09 PH1-3/VCSUB/TAS4/6/7 (169)        525 -> 411    2838-2974 H_STAR..BEEP glue (161)           482 -> 378
  330F-345B MA77..MA66/SPIN (148)             436 -> 381    1F1E-2097 to7/to4/TTX66M/STUBS7 (137)       367 -> 339
  3822-38DE BLINE/FLIP (90)                   304 -> 233    2468-2551 tk_y/tk_line/T_KFRAME (98)        289 -> 241
  3179-3223 ISDK/scoop/collision (82)         255 -> 219    74F8-7598 TT26 DA path (79)                 220 -> 210
  7DFC-7E67 MU1/MLU1-3/MULTU/FMLTU2 (56)      153 ->  98    2553-25C4 T_KOFF..k_setbuf7 (46)            151 -> 131
  23BA-2440 T_LINE/T_DOT/T_GAME (53)          151 -> 105    3BEE-3C5B STC1/KILL1 (51)                   148 -> 140
  2698-2738 G_SHIP..G_SHPPT (62)              146 -> 116    25C9-2647 G_CHAR/H_CHAR/H_DEL (63)          143 -> 142
  3229-3292 MA47/BURN (48)                    137 -> 133    3603-366D BOMB* (48)                        136 -> 128
  29B3-2A19 ELASNO/LASNO/NOISE (46)           133 -> 119    7D88-7DD7 MLS2/MLS1/MULTS (42)              118 ->  84
  2765-27BB G_DSTAR/G_HANG0/G_HLL9 (44)       115 ->  90    32A0-32CC MAC1 bounty/KS1S (20)              83 ->  47
  25 smaller ranges (226 instructions)        643 -> 596
  Total 2805 6502 instructions: 8330 -> 7122 bytes (2.97 -> 2.54 bytes per 6502 instruction).
link.py "code bytes" (cb.py): 101299 -> 99878 at 70b3fb0 (-1421); after merging master f86dc68: 97663 -> 96252 (-1411).
NOPs/iter by annotation (profile ticks of the code under these 6502 labels, gate POISON=0): 243.3 -> 214.8 (-28.5;
the DELL1K vsync wait excluded). Gate POISON=0 59912 -> 59868 at 70b3fb0; 59926 merged (master 59918-59939);
live+POISON pass. Sessions replayed IDENTICAL (state + both framebuffers, own live masks) on the merged build:
mf1 dd1 s00252 dm7 cr2 mn1 pr1 pm1 py1 cr3 dn1 dj1 eq1 (all but eq1 chosen from the BBC coverage, bbc.pct, of these ranges: together
they reach all of it that any kept session reaches).
- The carry is the trap: DORND reads it (ROL A), and many paths hand it a carry left several routines back. Found by
  replay (cpca PCDUMP and replay_bbc.mjs PCPEEK at DORND, comparing the carry and RAND at each call): ST2 (STARS2's
  EOR tail) must keep PIXEL2's carry because M%'s exit carry reaches the main loop's DORND at B4 A092 when MCNT wraps
  (hframe restores M%'s flags); TA64's DORND takes VCSUB's carry over the K3 OR test (AF' here), so TAS1 must exit
  with MVT3's carry; MA47's MSAR/LAS zero tests hand HITCH's carry to LL9's explosion DORND (INC/DEC, not OR A);
  SPIN/SPIN2 return DORND's or SFS1's carry, which BURN's next SPIN reads. Every 6502 CMP whose carry survives is
  CP + CCF here; AND/ORA under a live carry are RES/SET, BIT, PUSH AF..POP AF or EX AF,AF'.
- A is live into callees more often than it looks: CLIP2 is entered with A = XX15+5 (BLINE's STZ SWAP must not touch
  A); tk_y passes A = Y to k_kill (TYA:TAX); SPIN's TYA (A = Y, not DORND's value) before AND (XX0).
- Opcode slots stay as DB &21 / DW target (hstp/hsop, stle/stlm: pxpat and STARS1 patch the opcode); SMC writes into
  B7's k_pd operands use lab('B7',a) so x6z emits the O labels (a hand write alone does not create them).
- Pitfalls: @J shortened to JR from stale label distances (two plain JPs); plain JP/CALL bind kzpart units, which is
  what BPRNT's PHP..PLP loop and TT26's pushed X/Y need (a far @J frame would sit on the pushed bytes).
- What is left in M: nothing compiled. The stubs are as small as their template allows (CALL to4 / CALL t / JP to7);
  45_hot's M% hot path still clears the carry it would hand to the main loop's DORND on its QQ11 <> 0 exit (exact
  only by coincidence: MCNT = 1 there, where the 6502's last CMP leaves it clear too).

After merging master ea8cb9a: link.py code bytes 94136 -> 91631 (-2505), data 25345 -> 25269 (-76); gate POISON=0
59875 (master) -> 59824, live+POISON pass; cov sessions dj1 cr2 dd1 eq2 dm5 sv2 pm1 kc3 cr3 eq1 md1 mf1 IDENTICAL.
B4+B7 compiled code before this round: 3205 6502 instructions, ~8.9K bytes (2.79 B/instr); after: 6 single
instructions (17 bytes). Hand-written totals: A 2.47, B 2.13, C ~2.0 bytes per 6502 instruction reached.

## Link layer, runtime and leftovers for size, 4 December 2026 (branch of 488f4b6, role gL)
Base: master 488f4b6, gate POISON=0 59795, link.py code bytes 90220, segment free space 16994 bytes over 7 segments
(ends of seg0..6 EC61 FD1B EE59 F744 F8A0 F8CE FD10), runtime 814 bytes free, fixed data 20955.
| change | bytes | NOPs/iter | how measured |
|---|---|---|---|
| far calls: a cold target with ONE plain CALL/JP far site in a segment gets no G thunk: the site is LD HL,t : CALL/JP kzt<k>_<s> (the shared tail), 6 bytes, not 3 + 5 (254 sites); tails no longer need JR reach for those | -2 a site, ~-550 seg | ~0 (3 NOPs a call faster) | segment ends |
| kzpart: thunk estimate 3/site (one site) or 5/thunk + 8 per target segment, not 10 per thunk (KZTH's 16K check) | layout | noise | |
| segment data pads before page-aligned chunks filled with whole kzpart units (seg5: 185 + 23 bytes of pad) | -147 seg | 0 | segment ends |
| @J -> JR: distance from the site itself (zj<n> labels, previous pass of the same run, +-110), not from the last L label (could be far before the site); a JR that still fails assembles as JP next pass (ZJNO), as an inlined far site inside a hand JR's span does (ZGBAD); link.py retries up to 3 passes | 0 | 0 | |
| rt.asm: zbit (no caller: only x6z's compiled BIT used it) | -84 rt | 0 | runtime end |
| rt.asm: zirqm (written, never read); zesg's two vertices by one tail (-10); zvideo's CRTC loop (OUT (C),C / INC B) and pens from a table (-18); zacc_set/clr<m>_x as PUSH AF : LD A,m : JR into zacc_tsb/trb (-3 each, a CALL/RET faster) | -48 rt | ~-0.5 | runtime end |
| r_dq general boundary path (21_raster2 rze1-3, rzR1-3): one loop, IX = rzN+j (rzO = rzN-5), colours by swapping rzc0/rzc1 per step, rzeG shared by the loop and the right end | 425 -> 156 (-269) | 0 (0 in the gate) | listing rze0..rzf |
| stq_mp: the 2 x 20 per-slot operand stores by two DJNZ loops over the (asserted) constant stride of stqu<k>/stqt<k> | 147 -> 51 (-96) | 0 (mode switch 0.0003/iter) | listing |
| hzp_clA/hzp_clB: one hzp_clc (HL = the chain's table base) called from both | 206 -> 133 (-73) | ~0 (0.003/iter) | listing |
| DVIDT: two restoring steps a pass of a D-counted loop (DEC D keeps the carry) | 112 -> 19 (-93) | ~+7 (0.22 calls x 32) | cb.py, annotation |
| disc: zcmdrw sends nine bytes from zcb (ztrk/zsec live inside it); zcat's X/Y zeroing from B; zdend/zcat leave B-E to DOSCLI's override (zdos's only caller zeroes them) | 118 -> 82 (-36) | 0 | listing |
Totals against 488f4b6: segment free space 16994 -> 18432 (+1438; seg ends EB32 E920 FC1A FA74 FB4A F616 FBB9),
runtime free 814 -> 946 (+132), fixed data 20955 -> 20984 (+29, which data chunks land in fixed RAM moved with the layout):
about -1540 bytes. link.py code bytes (cb.py, which counts each @C/@J as 3 and sees no thunks) 90220 -> 89763.
Gate POISON=0 59795 -> 59801, live+POISON pass. Sessions IDENTICAL (own live masks): cr2 dm4 dd1 dm5 dj1 dm7 (all run
r_dq's general path: rzq_g/rzp_gen/rze1 hundreds to thousands of times, cr2 and dm4 the k = 3 right end too; stq_mp,
hzp_cl, zsave/zload, zesg), cr3 sv1 mf1. kc2 differs at iter 234 on this build AND on master 488f4b6 (not this work).
No kept session runs zcat (the disc catalogue): its change (X/Y zeroing from B = 0, no exit zeroing) checked by reading.
Far calls: 569 far call sites in segment code (296 through 112 shared G thunks, 254 inline LD HL,t : CALL/JP tail,
19 through row-31 zd thunks): G thunks + tails + the inline sites' extra bytes = 1593 bytes, 2.8 bytes a site beyond a
plain CALL (master: 2142 bytes over 577 sites, 3.7). zret/zfN/zd live in screen row 31, not in segments.
Left: G thunks with two sites (5 + 2x3 vs 2x6 inline: no gain); tails, one per (segment, target segment), 8 bytes each,
~28; a zfind/zsave shared walk saves ~5 bytes (not taken); zirq1/zirq5's CRTC writes as a table loop would cost
~30 NOPs a frame; kz2n2/kz2n3 sharing a tail costs ~6 NOPs a frame for 8 bytes.

## kc2 regression: WPSHPS lost the carry for the mis-jump's DORND, 4 December 2026 (role fK, on master 4fb1b22)
Kept session cov/kc2 (docked keys) replayed IDENTICAL on ea8cb9a and 540dcca (map M by hand: screens as the BBC at 400
iterations) and differed from 488f4b6 (gB4 merge) on: screen at iter 234 (two dust pixels in other places), state at
234 RAND+1..3 and the SX/SY/SZ tables. GBSKIP bisect did not link (compiled B4 back = NO ROOM), so found directly:
BBC PCPEEK at DORND (4:a03b) vs cpca PCDUMP at LB4_A03B (cfg 21) showed the same RAND into iter 234 and the first
differing DORND call entered with carry 1 on the BBC, 0 on the CPC, from Ze (ret a01f) <- GTHG (8fdc) <- MJP1. Iter 234
is a mis-jump: TT18 -> DORND >= &FD -> MJP: TT66, LL164, RES2, STY, then GTHG with RES2's carry, set by its ASL A
(&80 -> 0) and handed on through WPSHPS (no ships: LDA &0841,X : BEQ keeps it), ZERO and ZINF, into Ze's DORND.
57_gB4b's WPSHPS tested the slot with OR A, and its ADD HL,BC (slot pointer), ADD HL,DE and AND #&A7 (the AND of
byte 31) also changed the carry the 6502 keeps. Fix: INC A : DEC A for the test (S still right for JP M), the ADDs and
the AND inside EX AF,AF' (A after the AND is dead: the loop reloads it, FLFLLS sets A = 0). +6 bytes, cold (WPSHPS
runs at launch/hyperspace/death only): gate NOPs unchanged.
Sessions on the fixed build, own live masks, all IDENTICAL: kc2 (8000), kc3 eq1 pb1 sv1 px1 tr1 (8000), cs2 dn1 mk1
(12000). Gate POISON=0 59801 (unchanged), live+POISON pass. GRIND_BRIEF pitfall extended (ADD HL / AND break the
carry chain as well as OR A, and the chain can run through unrelated routines).

## Shared code: repeats found by tool and shared by hand, 4 December 2026 (role gS, on master 488f4b6)
tools/dupseq.py LST [CNT] finds repeated instruction runs in the linked code (build/out/elite.lst: every segment, the
runtime and the row-31 thunks): runs of whole instructions >= 6 bytes, no label inside, relative jumps landing inside,
stack balanced; CALL/JP compare by target name with far-thunk prefixes dropped. It ranks them by the bytes a shared
helper saves ((k-1)L - 3k - 1, or - 3k for a tail ending in RET/JP) less r times the CALL/RET cost from a PROFCNT file
(5 B/NOP by default), and names each copy's routine and override file. --fuzzy N lists near-identical runs (operands
wildcarded, >= N instructions) with how many instructions differ: merge candidates and per-copy unrolls.
What it found (gate PROFCNT of master 488f4b6, POISON=0): exact repeats worth ~9.3K bytes before pricing, ~3.7K after
the 5*c rule; almost all of both is in the older hot files (MVS5/MVS4 macros, dzmm multipliers, raster store runs,
stardust and star-plot unrolls), priced at 1-5 B/NOP. The new hand-written cold files (57_gB4*, 64-67, 70, 72) have few
exact repeats >= 6 bytes (~300 bytes in all: small idioms such as LD A,C : ADD A,A : LD E,A : LD HL,UNIV ...); their
repetition is parameterised (CP n : JR NZ : SCF : @J x key ladders, IX+d loops with other offsets), which a CALL does
not pay for. The near-identical list pointed at macro-generated unrolls in warm code, which is where the bytes were.
Built (bytes = cb.py code bytes deltas in order; NOPs/iter by annotation, gate PROF of each build against master):
| change | bytes | NOPs/iter |
|---|---|---|
| STUBS7/STUBS4 (72_gM): a stub is CALL gmto<bk>x : @J t (6 bytes, was 9); gmto<bk>x maps the bank and leaves to4/to7 as t's return address | -266 | +1.3 (0.15 calls/iter, +9 NOPs a call) |
| MVS5 inline copies (50_b4 _cv5sub): the rare negative-result tail (24 copies) shared, czCVnegB / czCVnegA | -355 | ~+1 |
| dzm24 m = 16..32 (50_b4): one shift-add loop (code in A', sentinel bit) for the 17 rare multipliers (0.13 of ~6 calls/iter) | -606 | +8.3 |
| r_dq/rzp boundary set-up _ldc (21_raster2): one copy (rzldc), called from rzq_g, rzp_sg, rzp_oe, rzld | -198 | +2.2 |
| R_POLY's vertex scan hzsc_0..7 (60_frame): one loop over the vertices (0.45 polygons/iter) | -180 | +15.1 |
| XX16 transpose in LL9's bzv72 (50_b4): CALL bzxt16 (the third copy) | -35 | ~+0.5 |
| LL51 (50_b4, B4 A865): the three XX16 rows by one loop (DE' walks the row, the pushed HL the XX12 pair) | -326 | +8.4 |
| MVEIT's ships pitch group (RAT2 = 186, 0.04/iter): the three pairs by the out-of-line MVS5 (LM_3E62) | -655 | +29.1 |
| DVIDT (54_b4y): 16 steps as a loop of 4 x 4 (D counts, DEC keeps the carry) | -79 | +3.7 |
| R_STARPLOT stqo1..20 (21_raster2): each loads y/x and calls one dispatch stqoG; empty slots leave first; stqt patched once | -427 | +8.0 |
| L_REC (60_frame): the three axes' halved INWK loads by fzl_ax (loop of 3, then the dot and r32) | -122 | ~+8 |
| F_SHIP's and f_proj's 29-byte record copies (60_frame _FS/_FPJ): a loop two bytes a pass (_fzloop) | -190 | ~+10 |
| R_POLY's clipped-edge set-up (60_frame hzp_clA/hzp_clB): one copy, hzp_clc | -34 | 0 |
| dead code (no reference left in the linked asm): WPLS (B4 9DB1), r_div8 (B5 9840), B5 9813, MU5 (M 7CB2), the T_ trampoline M 2453, the STUBS4 stub M 21D5, H_DOT's M 2F3E, czq, the planet's zf16s/zfdivs/zfsbig | -212 | 0 |
| zbit (rt.asm, the BIT helper for compiled code: nothing compiled calls it) | -76 rt | 0 |
Totals against master 488f4b6: link.py code bytes 90220 -> 86535 (-3685), data 25269 (same); fixed data 20955 ->
20556 (-399, layout); runtime free 814 -> 2093 (zbit, and the fixed-data layout moved RTLIM up). Gate POISON=0
59795 -> 59890 (by annotation +85: the changes +110, the thunk mix -25), live+POISON pass. Sessions replayed IDENTICAL (state + both framebuffers, own live
masks): px3 dm5 sc1 cr2 pt3 pn2 dj1 on the final build;
dd1 eq1 mf1 pm1 kc3 mk1 sv2 on the build before the last four rows (stqo empty-slot test, fzl_ax, _fzloop, hzp_clc).
- Pitfalls met: a register the copy left as a constant is live after it: f_proj's unrolled copy ended with DE = 12 and
  the fzpj2 path hands Y = 12 on (the title's rotating ship desynchronised cr2 at iteration 23: LD E,12 after the loop);
  an empty star slot (R_SS = 0) had to leave before the shared dispatch, not inside it (+23 NOPs a slot otherwise);
  inserting a shared body inside a macro pushed a JR out of range (hzp_cl's JR to hzp_na: JP now); 22_raster3's
  _szvconv counts its rewrites (assert >= 18 now: one _ldc copy, not four).
- Found, not mine: session tr1 differs from iteration 243 (RAND, ZP 3-5, and a ship slot at &BA1) on master 488f4b6
  itself (same result on the base build), so it is not in the list above.
After merging master 4fb1b22 (gL: link layer, zbit, r_dq loop, stq_mp loops, hzp_clc, DVIDT 2-step): where both did the
same thing master's version is kept (zbit removal, hzp_clc, DVIDT); stq_mp keeps gL's stqcp loop and patches the one stqt
operand. link.py code bytes 89763 (master) -> 86266 (-3497), data 25269 (same); runtime free 946 (same); fixed data
20984 -> 21138 (+154, layout). Gate POISON=0 59801 (master) -> 59869 (+68), live+POISON pass. Sessions replayed IDENTICAL
on the merged build: cr2 dm4 dd1 dm5 mf1 eq1 px3 sv2.
Left (found by dupseq, not taken; priced at the 5 B/NOP rule or not worth the risk):
  - hot unrolls at or under ~5 B/NOP: szw/szwx/szk/szkx/rzs store runs as one shared run (~126 B each, ~26 NOPs), star
    plot stqu<k> x20 as an IX/IY loop (~700-1900 B for 130-260 NOPs), MVS4's 12 inline MADs as a subroutine (2.7 B/NOP),
    MVEIT's ships yaw group (RAT2 185, 0.52/iter) by a loop (~5.5), czv4az/czv4bz -0 fixes (~4.6), dzmm1-15 (5)
  - f_ship's 8-vertex gather gzsh_cr as a loop (~110 B for ~14 NOPs; needs a free index register there)
  - cold code: repetition is parameterised (CP n : JR NZ : SCF : @J key ladders in 57_gB4a/70_cold, IX+d loops with
    different offsets in 67_gB6F f_lines/fln, LL9's sign-add blocks bzf/bzs), where a table or helper costs as much as it
    saves; exact repeats >= 6 bytes there total ~300 bytes of small idioms
  - session tr1 differs from iteration 243 on master too (RAND / a ship slot): not investigated here

## Cold UI code table-driven, 4 December 2026 (role gT, on master d6b6001; tools/ovr.d/70_cold.py)
Brief: make the docked/UI code's parameterised repetition (key ladders, print runs, set-up sequences, loops differing in
offsets) table-driven by hand. Survey first (build/gT_work scripts over the ovr.d sources and the linked listing):
- print runs (LD A,n : @C TT27/DETOK/TT26/spc/plf..., XC/YC/COL stores, SCF between): every straight run of two or more
  calls in the cold files, priced as a script (CALL walker + 1-2 bytes an op + end byte), saves 91 bytes in all before
  the walker (~35-40 bytes, and it must live in rt.asm, since an inline-data CALL cannot be a far call). The runs are
  short (the longest saves 8): the screens interleave tests and computed arguments. Not built.
- key ladders: TT102 (B4 A1EC) is the only real one. Each entry is CP : JR NZ : SCF : LD HL,t : JP kzt0_3 (11 bytes,
  the targets are far M stubs); a key/DW table needs an F_ thunk in rt per target (6 bytes) plus a dispatcher: ~10
  bytes in all. Not built. FREEZE's option keys are already a table (DKS3 loop over the &805E key list).
- loops differing in offsets / parameter tables: EQSHP's et5..etB cascade (below); STATUS's equipment flags (~14 bytes
  net once XX4 = 117 and the carry/Y per call are kept exact: not built); HALL's three HAS2 calls (no gain).
Built:
| change | bytes (cb.py) | NOPs/iter |
|---|---|---|
| EQSHP et5..etB (items 6-11): one loop over czett (new value, address in page &0C), Y = 111 + item - 6, pres/dn exits as the 6502 | -31 | 0 (EQSHP's purchase path does not run in the gate) |
| TT22's tail (QQ19 from QQ9/QQ10, COL = GREEN, into TT15) is TT103's: @J TT103 (TT66 left QQ11 = 64: its BMI not taken) | -25 | 0 (docked) |
| TT224: gnum's own set-up (R = 0, T1 = 12, X = 12) was repeated before its JSR gnum: dropped | -10 | 0 |
| czqq2 (hyp1's and TT170's QQ2 copy): the source pointer went in HL across @C (a far call's thunk loads HL); two entries czqq3/czqq2 load it themselves | +1 | 0 |
| czfn (wfile/rfile name copier, HL across @C): leaves by JR to rfile's last RET, so no split point remains and the three stay one piece | +1 | 0 |
cb.py code bytes 86271 -> 86204 (-67), data 25269 (same). Gate POISON=0 59869 -> 59890 (+21: layout; the build without
the TT22 change gives the same 59890), live+POISON pass.
- Found on the way: master d6b6001's czqq2 takes HL across @C. With the TT22 change the partition moved czqq2 away from
  hyp1 and the gate diverged at iteration 648 (QQ2 copied from a code address: WLOG=C9A showed the LDIR source). The
  same bug was fixed on master meanwhile (e69983e, source in BC); this version is a byte shorter.
Step 2 (after merging master e69983e): cold set-ups with the value inline, by two runtime helpers (src/rt.asm, always
mapped, so a plain CALL from any segment reads the byte from the caller's segment): CALL zixc : DB n replaces
LD A,n : LD (XC),A and CALL zicol : DB n replaces LD A,n : LD (COL),A (A = n and the flags as before; HL lost: every
site checked dead, the next HL use is a load, a far @C/@J or RET). 48 sites (70_cold 41, 57_gB4a 4, 57_gB4b 3); the
6502 YC/QQ17 stores (6 and 8 sites) and LD HL,YC : INC (HL) (7) do not pay for a helper.
| change | bytes (cb.py) | NOPs/iter |
|---|---|---|
| zixc/zicol inline-byte set-ups, 48 sites | -48 (runtime +16: 2466 bytes free before) | 0 (gate unchanged) |
Totals: cb.py code bytes 87349 (master e69983e) -> 87232 (-117: step 1 -69 after the merge, step 2 -48), data 21114
(same); runtime +16 (2450 free). Gate POISON=0 59901 = master e69983e's 59901 (built here), live+POISON pass.
Sessions replayed IDENTICAL (state + both framebuffers, own live masks) on the final build: eq1 eq2 pr1 dd1 mk1 px1 md1
pt3 dm5 dj1 kc3 cr2 sv2 pc1 pn1 py1 (EQSHP purchases, charts, buy/sell, disc save/load, status, title, flight messages,
hyperspace countdown); eq2 md1 pr1 also on the step-1 build.
What is left / why the yield is small: the cold UI code was already written for size, and its repetition is mostly
argument-computing code between calls, not data. The table forms that remain (print-script walker ~50 net, TT102 key
table ~10, STATUS flag table ~14 with exact XX4/carry/Y) each save less than the risk of reproducing TT27's carry and Y
per call is worth. Inline-value helpers in rt pay only for targets with >= ~9 sites (XC, COL); a call target with the
token inline needs a far-callable entry per target (an F_ thunk in rt, 6 bytes), which only DETOK (14 sites) and TT27
(13) would just repay. The larger remaining cold-code gain is structural (disc overlays for the docked screens), not
tables.

## Fixed RAM audit and reuse, 4 December 2026 (role gW, on master e69983e: tools/link.py, link_tail.py, kzpart.py, cpce)
Read and write map: cpce RPROF and a new WPROF (writes per (segment, address), same format) over the gate and all 36
sessions/cov replays (all IDENTICAL) on master e69983e; classes per byte: read, written, both, untouched.
BBC low image &0000-&1F1D (7966 bytes, loaded by cpce from init.main, compared regions ZP 0-&E3, K% &400-&7FF,
WP &841-&CA9, SUNPK &CCF-&CF4): 1282 bytes are never read or written on the CPC, 498 only read (constants). Of the
untouched bytes, outside the compared regions and safe by construction (not data dependent):
| range | bytes | BBC role |
|---|---|---|
| &0194-&01FF | 108 | 6502 stack page above XX3's largest heap (37 vertices x 4: the Transporter); the CPC stack is at &3Dxx |
| &0800-&0840 | 65 | MOS workspace between K% and WP |
| &0CF5-&0CFF | 11 | VEC (the BBC's IRQ1V copy) and free bytes |
| &0FFA-&0FFF | 6 | DFSIN (BBC disc flag) and free bytes |
| &10C0-&10FF, &1CC0-&1CFF | 128 | DFSST/DFSST2 (DFS's HAZEL bytes, put back by the BBC's DOSCLI) |
| &111B-&1132, &1BBB-&1BFF, &1DE4-&1DFF, &1F00-&1F1D | 151 | the shared workspace's free gaps (WS_KGAP, WS_GAP ...) |
| &18C0-&18FC, &19C0-&19FF, &1B80-&1BB7 | 181 | tails of the CPC's own 192-row NDX tables (20_raster.py) in the BBC's R_NDX0-3 room |
Left alone: untouched bytes inside the compared regions (WP's LSY2 tail/LSO &9A0-&B45 is read by the BBC in the gate,
so the compare needs its values; K% line heap, dashboard bytes), row-indexed arrays whose unused rows depend on the
data (R_PYH+8.., R_NDX0+72 ...), ZP &F0-&FF (13 bytes of MOS zero page) and STLZT's tags 0-7.
Elsewhere in banks 0 and 2: the KZSCR page &BF00 (zxl's target for &C000+ pointers: never in a good run, ZXLHI is a
gate failure) was never touched; &3F01-&3F3E and &3F42-&3F43 (between the IM 2 vector at &3EFF and zirq's JP at
&3F3F) were zero fill of im.bin; the stack never went below &3D74 (SP from &3E00); LB7_BF00 (R_NDISCR, 256 bytes in
fixed RAM) is indexed by row 0..191 only; a B5 data chunk started with a 164-byte DS (BBC code bytes &9925-&99C8, kept
only for the page offset of what follows) and held another of 90 (&99E1-&9A3A).
Changes:
- AREAS: the low ranges above, &3F01-&3F3E, &3F42-&3FFF (was &3F44), &3C00-&3D3F (was -&3CFF: STKFLOOR = &3D40;
  cpce's WILD check now stops a run with SP below it, build/out/stack.txt), bank 2 to &BFFF (KZSCR still &BF00 in
  zxc, so a stray pointer is still reported by ZXLHI). im.bin split in two (the vector, zirq's JP): its zero fill
  had covered &3F01-&3F3E. RTMIN &2480 -> &2300 (the runtime ends at &2282: 126 bytes of margin).
- DROP B7 &BFC0-&BFFF (63_data.py); data chunks lose a leading code-cover DS and are cut at one of 8 bytes or more
  (link.py _dssplit: each part keeps its labels' page offsets; checked against the labels' BBC addresses).
- Fixed code (link.py _fixcode): partition units that reference no other unit except through far-capable forms
  (@F direct calls, which become global far calls from fixed RAM) and no segment data are placed, after the fixed
  data, in the holes left (runtime area from the top, bank 2, low RAM), largest first, units with cross-segment
  calls in first; sizes are assembled exactly (two rounds, JP then JR, as the link's passes). They leave the
  segments: every segment calls them near. cpce allows code there (build/out/fcode.txt), and CMP ignores CPC writes
  in fixed RAM inside the BBC image (lowfix.txt).
- Segment data into what holes remain (link.py _dataspill): a segment's private chunks, largest first, best fit.
Result against e69983e (link, cpce):
| | e69983e | gW |
|---|---|---|
| segment bytes used (8 segments, to the zsid pad) | 90787 | 85798 (-4989) |
| cb.py code + data | 87349 + 21114 | 87349 + 20796 (-318) |
| fixed code moved out of segments | 0 | 38 units, 4693 bytes (3734-868 bank 0, 1827 bank 2) |
| segment data moved to fixed holes | 0 | 18 chunks, 165 bytes |
| fixed RAM unused (holes + runtime free) | 3686 (1204 + 2482) | 128 (2 + 126) |
| gate POISON=0 | 59901 | 59893, live+POISON pass |
All 38 leaf units fit (none left as candidates): more fixed code needs units with far @C/@J out (a global far call
each: slower, and a frame like a G thunk's) or more fixed room.
Sessions: 12 sessions/cov (cr2 mf1 sc1 dm4 eq1 mk1 dd1 px3 kc2 dm5 sv2 pt3) IDENTICAL on the merged build; all 36 IDENTICAL on the first pass of this (before the exact-size round and the master
merge; same code, other placements), with a fresh RPROF/WPROF: the stack still bottoms at &3D74, no WILD, no ZXLHI.
After merging master 5fb45f5 (gT cold UI: its runtime grew by 16 bytes), against 5fb45f5:
| | master 5fb45f5 | gW merged |
|---|---|---|
| segment bytes used | 90692 | 85771 (-4921) |
| cb.py code + data | 87232 + 21114 | 87232 + 20796 (-318) |
| fixed code / segment data moved | 0 | 37 units 4663 bytes / 17 chunks 129 bytes |
| fixed RAM unused (holes + runtime free) | 3602 (1136 + 2466) | 110 (0 + 110) |
| gate POISON=0 | 59901 | 59893, live+POISON pass |
6128 picture on the merged build (bytes):
- bank 0 (16384): BBC low image 6548 (compared regions 2419; the rest 4129: game state and workspace read and
  written 4024, read only 25, written only 25, untouched but data dependent 55) | CPC fixed data 4754 (fix2 &200-&3FF and
  fix3 &D00-&DFF inside the image, the reclaimed low ranges, &2C00-&37FF, &3C00-&3D3F, &3E00-&3EFD, &3F42-) | fixed code
  2836 (&2300-&2BFF, low ranges, &3F01-&3F3E, ...) | runtime 884 (&1F1E-&2291) | zxc/zxd/zrl/zrh 1024 (&3800) | stack
  192 (&3D40-&3DFF, deepest &3D74) | IM 2 vector and zirq 5 | free 141: the runtime's margin 110 (&2292-&22FF) and 31
  (&2F22-&2F3F, after the BBC's &2C00 block, which sits at its own address; &3EFE).
- bank 2 (16384): fixed data 14557, fixed code 1827, free 0.
- Not reclaimed, inside data that is placed whole: bank 2 chunks hold ~2.1K never read in any session (blueprints of
  ships no session meets, row arrays sized for the worst case: LX_0240/LX_0300 tails, zcmd's 48 spare bytes ...), the
  BBC's &2C00 block ~250, zxc/zxd entries for pages no pointer reaches in this layout (every page &00-&BF can be a zxl
  target in some layout), zrl/zrh rows 192-231 and 240-255 (row 31 is thunks; the dashboard draws without them).
Left: more fixed code needs non-leaf units (far @C/@J out: global far calls, priced by their calls/iter) and room;
the runtime margin (RTMIN) could follow the runtime's measured end; screen row 31 of blocks 5 and 6 (~110 bytes a
bank, one copy per screen bank) could hold constant data duplicated in both banks.
## Screen banks audited and their holes used, 4 December 2026 (role gV, branch of master 5fb45f5)
Question: of the 32K the two screens take (banks 1 and 3 at &4000), how much is really needed?
Measured with two new cpce audits (emu/cpce.c): SMAP=file (per byte of banks 1 and 3: written / read / fetched as
code, while that bank is at &4000) and XCFG=file (per (segment, pc): fetched with bank 1 and/or bank 3 at &4000), over
the gate (10,000 iterations) and all 36 replayable sessions/cov replays (s36f has no bbc.snaps), on master 5fb45f5.
Layout facts: 64 bytes a line, R1 = 32 (every column shown), 31 character rows shown (section A: 24 rows, R12 = &10 or
&30 by the front buffer; section B, the dashboard: 7 rows, always R12 = &33, i.e. bank 3 from row 24); row 31 of the
eight 2K blocks is never shown (the boot frame and zirqrs's recovery frame show 24 rows).

| area (per bank) | bytes | bank 1 (buffer 0) | bank 3 (buffer 1) |
|---|---|---|---|
| rows 0-23 (space view) | 12288 | all written and read; compared (buf0 hash = BBC layout &0000-&2FFF) | all written and read; compared |
| rows 24-30 (dashboard rows) | 3584 | never written, read, shown or compared (cpce hashes only 0x3000 of buf0) | shown; 2232 written (indicators, scanner), the rest the static image; compared (0x3E00) |
| row 31 (offset &7C0-&7FF, 8 x 64) | 512 | far-call thunks: zret (block 0, 64), zfN (block 1, 64), 10 zd/zc thunks (blocks 2-5, 180); blocks 5 (46 left), 6, 7 and 10-byte tails empty | the same thunks (one copy per bank) |

The dashboard already exists only once: the BBC Master build keeps it in shadow RAM only (timer 1 sets ACCCON D in line
191; main RAM &7000-&7FFF holds the quarter squares and hot code, elite-qs.asm), and the CPC shows it from bank 3 only
(zirq1, R12 = &33). The framebuffer compare already covers buf0 only to row 23 (t1 hash over 0x3000 bytes) and buf1 to
row 30 (0x3E00). So bank 1's dashboard rows were 3584 bytes of RAM nobody used: no CRTC or compare change needed.
Docked versus flight: XCFG shows the docked/UI code runs with bank 1 at &4000 only (of the segment code's listed instructions, 23,842
were fetched only with bank 1 mapped, 2,071 only with bank 3, 17,657 with both, 5,313 never), so in direct mode one
buffer is drawn and the other keeps the last space frame, which f_enter reuses (repaired incrementally, compared every
iteration): not free. The one window where a buffer is dead is GSTASH (after a disc command, buffer 0 until f_b0new
clears it): 12K usable only by a disc overlay. No other hidden rows or columns exist.

Free, per screen bank: bank 1 rows 24-30 3584 bytes (usable only with bank 1 mapped); row 31 (both banks, one copy
each, so it holds a byte of content per pair) 64 (block 7) + 46 (block 5) + 64 (block 6) + 3 x 10 tails, the
blocks 5-6 part only while the link keeps 10 or fewer zd/zc thunks (ZTN allows 15, blocks 2-6).

Used (tools/link.py SCRH1 / SCR31, emitted by link_tail.py as h1_<n>.bin / r31_<b>.bin in the loadmap):
| item | where | cb.py bytes | other |
|---|---|---|---|
| zhst: TKN1 + RUTOK Huffman stream (72_gD2text) | bank 1 rows 24-30, linear offset 0 | -2685 | |
| zqst: QQ18 Huffman stream (73_gD2qq) | bank 1 rows 24-30, offset 2685 | -730 | |
| zh_r / zq_r bodies (13 each) -> rt zh1r; LD (V),DE -> CALL zh1t (+1 each) | runtime | -24 | runtime +82 (zh1t 24, zh1r 58) |
| zqx 37, zhcnt 14, zqcnt 10 | row 31 block 7, both banks | -61 | |
| total | | 87232 -> 83728 (-3504) | runtime end &225E -> &22B0 (2384 free); fixed data 19500 -> 19303 (relayout); segments 8 (sum 90543) -> 7 (sum 87370) |

zh1r maps bank 1 for one LD E,(HL) (DI ... EI around two OUTs, about 6 us), steps V from a block's &x7C0 to the next
block's &x600, and returns E = byte*2+1 with the carry = bit 7 as the old readers did; A, HL, BC, D kept. zh1t turns
the group start (now a linear offset: zhst = 0, zqst = 2685) into an address. Cost: 74 NOPs a stream byte instead of
27; gate POISON=0 59901 -> 59909 (+8: DETOK/ex in flight messages), 438 bytes per NOP. Bank 1: 3415 of 3584 used,
169 left; row 31 block 7: 61 of 64.
Protection: cpce's ROW31WRITE check now covers block 7 too (a < &8000), and HOLEWRITE stops on any write to offset
&600-&7FF of a block while bank 1 is at &4000 (session.sh and coverage.py treat it as a failure).
Not done: the zhs/zqs/zhx tables (87 + 46 + 70) in the 169 bank-1 bytes or blocks 5-6 of row 31 would need bank 1
mapped across zhsym or DETOK's sum loop (interrupts off for up to ~0.8 ms, or zxs = 1 meanwhile with the interrupt
code checked not to touch &4000-&7FFF) or a ZTN cap of 12: under 200 bytes, left.
Budget picture: master 108.3K (cb.py 87232 + 21114) against ~87K -> 104.8K (83728 + 21114); the screens' real need is
32K - 3584 (bank 1 dashboard rows) - 512 (row 31 pairs), of which 3415 + 61 now hold content and 308 the thunks.
Verification on the final build (master 5fb45f5 + this): gate POISON=0 59909 (master 59901), live+POISON pass; all 36
replayable sessions/cov replays IDENTICAL (state + both framebuffers, own live masks), none stopped by HOLEWRITE,
ROW31WRITE or WILD (text-heavy ones among them: eq1/eq2 purchases, md1/pt3 missions and briefings, px1 data on systems,
pn1/pn2 title and commander load, kc2/kc3 keyboard screens).
## Far-call latent bugs and tools/farcheck.py, 11 December 2026 (role fL, on master 5fb45f5)
A far @C/@J goes through a thunk: on entry HL = the target address and B' C' are changed; on return B' C' are changed
(through the global F_ thunk also HL and A' F'). A, F, BC, DE, IX, IY pass. Code that keeps or passes HL/BC'/AF' across
an @C/@J, or assumes H = 0 from its caller, works until a merge, relayout or JP->JR moves the partition.
- dm7 on the density merge (0173678; IDENTICAL on master and on b41e0b8 alone) desynced at 1056. RWATCH=75 (BBC) and
  WLOG=75 (CPC) on the replay: the BBC writes DELTA = 14 at DOKEY's STA DELTA (B4 A4BA, docking computer on), the CPC 16:
  DOCKIT's result INWK+27 differed. 72_gM's TAS7 (gmtas7) ends "XOR (HL) : @J M gmts71" with HL = &16+C, and gmts71
  starts DEC L : DEC L: it takes HL from TAS7. The RET before gmts71 is a split point, and in the merge's layout gmts71
  landed in segment 0, TAS7 in 4: JP M,G4_gmts71 (HL = gmts71's address) -> wrong INWK vector -> speed. Fix: plain
  JP M,gmts71 (kzpart binds the two units into one segment; 0 bytes, 0 NOPs). Density merge + fix: dm7 IDENTICAL through
  6000 iterations, gate 60246 POISON=0.
- Case 1 (JP czfx/czfnx -> JR in 50_b4, gate divergence at 648 with &C9A-&C9F and XX16 wrong): &0C9A-&0C9F is QQ2, the
  6-byte LDIR destination of 70_cold's czqq2, entered "LD HL,source : @C czqq2" in b41e0b8 (master d6b6001): the same
  HL-across-@C bug gT found at 648 (NOTES "Cold UI code table-driven") and master fixed in e69983e/c6d6c0e (czqq2, czfn).
  Not reproducible on master: JR variant on 5fb45f5 GATE PASS 59901 (the JR does not move master's partition), and on
  b41e0b8/0173678 with JR both modes pass in this tree (the density agent's own layout must have differed). farcheck
  --all on b41e0b8 flags czqq2 (2 sites) and czfn (2 sites) with the others below.
- Found by farcheck --all on master, fixed: 43_logic4's LM_32CC (MA8 FAROF test) did LD L,133 : BIT 7,(HL) assuming
  H = 0 from MA8, reached through two @J (nz15r -> LM_32A0, LM_32A0's @J Z): LD HL,133 (+1 byte, runs on the kill path
  only). 10_platform's SOINT sound write LM_297C called zsn with @C: SOINT runs in the interrupt with the interrupted
  segment's (zsid) parked in C', which a far call's zfN/zret thunks overwrite (they load all of BC'; link_tail.py's
  comment said B' only, corrected): now a plain CALL zsn (binds zsn's RTX block to it).
- tools/farcheck.py (HACKING.md "Far-call check"): z80flow's liveness/summaries with this link's thunk forms modelled
  (G, zc/kzt pairs, zd, F, @JX; zixc/zicol inline bytes; x6z's PHA PUSH HL reads H only; unknown code taken to follow the
  convention). Default: the far sites of this layout; --all: also every near @C (link.py now emits a ;@Cn comment
  before each, binaries byte-identical) and @J (zj<n>) not in the same piece as its target, as if far. z80flow's model
  fix: row-31 thunk images (banks 1/3) load at &4000+ (were decoded from &0000+: 564 decode mismatches).
  Results: density merge 0173678: 1 finding (gmts71) = the dm7 bug, nothing else. b41e0b8 --all: gmts71, LM_32CC,
  czqq2 x2, czfn x2, zsn. Master 5fb45f5 (gmts71 near in its layout) with the gmts71 fix: default 0 findings (629 far
  sites), --all LM_32CC and zsn. Final build: see below.
Final build (master 5fb45f5 + the three fixes): gate POISON=0 59905 (master 59901: layout), live+POISON pass; the case-1
JR variant on it: live+POISON pass, 59905. farcheck: 630 far sites, 0 findings; --all (806 near @C/@J as if far) 0
findings. Sessions replayed IDENTICAL (own live masks): dm7 dm4 dd1 cr2 dm5 kc2 pt3 mf1 sv2 eq1.
Not covered by farcheck: values kept on the stack across a far frame (kzpart's stack binds), self-modifying stores into
code of another segment through computed pointers, and callees it cannot see into beyond their first unknown point.
## Grind routines restructured for size, 4 December 2026 (role gH, on master d6b6001)
Fresh profile of master d6b6001 (PROF + PROFCNT, gate POISON=0 59869, link.py code bytes 86271). Hand-written routines over
~150 bytes with their unroll/copy cost (bytes over a compact hand version; NOPs/iter from the profile):
| routine (file) | bytes | NOPs/iter | extra bytes of the fast form |
|---|---|---|---|
| R_STARPLOT stqu<k> x20 + stqo<k> x20 (21_raster2) | 2214 | 1456 | ~1700 (one copy + loop) |
| MVS5 inline pairs: planet x6, ships' yaw x3 (50_b4 _cv5) | 2243 | 1277 | ~1300 (a subroutine) |
| MVS4 czv4: 12 MADs inline (50_b4 _czmad) | 2421 | 2179 | ~1450 (a subroutine) |
| dzm24 dzmm1..15 specialised (50_b4) | 748 | 337 | ~400 |
| LL17 (B4 AC32): 9 normalisations inline (50_b4) | 692 | 67 | ~330 |
| f_ship's gather gzsh_cr x8 (60_frame) | 425 | 275 | ~160 |
| f_sight's 20-row colour fix _varm (60_frame) | 171 | 24 | ~120 |
| raster core szw/szk/szwx/szkx/rzs store runs (22_raster3) | 128 each | 28-182 | ~126 each (shared run: ~4 B/NOP, not taken) |
| rzx, cze, czg, czd, bzm, pz_zqp, pz_zr (hot cores, 9-15 runs/iter) | 230-590 | 290-1170 | little: already loops, any cut costs > 1/5 NOP a byte |
Built (bytes and NOPs/iter by annotation: PROF of master d6b6001 vs the final build, the code under each routine's labels):
| change | bytes | NOPs/iter | B/NOP |
|---|---|---|---|
| R_STARPLOT: the 20 slots as a loop of 4 passes over 5 copies (IX = R_SS+k, R_SX = IX+21; IY = R_SY+k), the out-of-line stqo<k> 5 copies too; stq_mp patches 5 stqcp operands | 2214 -> 1064 (-1150) | +92.8 | 12.4 |
| MVS5 pairs as two subroutines czcv5p (planet shifts) / czcv5s (ships' yaw group): DE = x, BC = y -> x' in czcvx, y' in DE; call site LD DE,(x) : LD BC,(y) : CALL : LD (y),DE : LD HL,(czcvx) : LD (x),HL | 2243 -> 953 (-1290) | +136.1 | 9.5 |
| MVS4 MAD: the opposite-sign path (magnitude subtract, -0 and sign fix-ups) one subroutine czmadd for the 12 MADs, same-sign path still inline | 2421 -> 1417 (-1004) | +75.8 | 13.2 |
| dzm24: m = 6, 7, 14, 15 as 2*(x*(m>>1)) (+x): CALL dzmm<j> : JR dzsh / dzsha | 748 -> 647 (-101) | +10.4 | 9.7 |
| LL17 (B4 AC32): the nine entries 52..36 by a DE loop | 692 -> 332 (-360) | +6.6 | 55 |
| gzsh_cr: the face's vertices by a loop, IX = the &EC0/&EE0 store pointer | 425 -> 269 (-156) | +16.4 | 9.5 |
| f_sight _varm: four runs down a character row (H += 8, DJNZ) instead of 20 copies | 171 -> 75 (-96) | +13.3 | 7.2 |
| JP -> JR (hand JP / JP cc to a hand label in reach, every instance of the source line; not patch slots, not 6502 labels) in 20 21 22 31 32 40 43 53 54 60 61 | -51 | ~-0.5 (untaken JR is 1 NOP faster) | free |
Totals: link.py code bytes 86271 -> 81771 (-4500), data 25269 (same); fixed data 21138 -> 20958 (layout); runtime free 946.
Gate POISON=0 59869 -> 60186 (+317; by annotation +275, the rest layout and far-call mix), live+POISON pass.
Sessions replayed IDENTICAL (own live masks) on the build before the last three rows (stars, MVS5, MVS4, dzmm, gzsh):
cr2 dm4 dd1 dm5 mf1 eq1 px3 sv2 pt3 pn2 dj1 kc2, and the same twelve again on the final build (b41e0b8); dm7 IDENTICAL
on b41e0b8 (6000 iterations).
After merging master e69983e (gD2 data grind): link.py code bytes 87349 (master) -> 82849 (-4500), data 21114 (same);
gate POISON=0 59901 (master) -> 60261 (+360; 39 NOPs under 60,300), live+POISON pass. Sessions on the merged build: cr3 mk1
pm1 IDENTICAL; dm7 DIFFERS: the replay desyncs and stops at iteration 1056 of 6000 (iteration 1055: ZP &75 = DELTA 0x15 vs
0x13 and every ship's z low byte off by 2), while dm7 is IDENTICAL on master e69983e and on b41e0b8 alone. Not resolved:
with the JR finding below it looks like a layout- or speed-sensitive fault that the combined layout exposes (the speed key's
held-key count?); check dm7 before this goes into master. If NOPs are needed back, cheapest first: _varm runs (+13 NOPs,
96 B), gzsh_cr loop (+16, 156 B), MVS5 planet pairs inline again (~+106, ~1000 B).
- Found, not fixed (worth a look by whoever owns LL9 / NWSTARS): converting the three JPs "JP czfx", "JP czfnx" (50_b4's
  LL9 face loop at B4 AC9E) to JR, which changes no semantics, makes the gate diverge at iteration 648 (INWK+21/22 ->
  XX16 &24/&25 and a ship slot &C9A-&C9F wrong). "JP Z,czCDv12" alone is fine. Removing that split point changes the
  segment partition (29 more far-call sites; NWSTARS' three DORND calls among the new far ones): something in the code
  is layout-sensitive (a value carried across a call that becomes far: HL, BC', AF'; or a page assumption). Those three
  stay JP here; reproduce with them as JR.
Left (priced): the store runs as one shared run (~4 B/NOP); MVS4's same-sign MAC as a call (+8 NOPs x 28/iter: ~4.5);
czv4az/bz -0 fix blocks as a loop (~6, small); LL9's per-face sign-add blocks (bzf/bzs/bzd, parameterised); the planet
(30-32) and raster (22) cores are loops already; the headroom left is ~110 NOPs under 60,300.
## Data size, 11 December 2026 (role data, on master b057d9c)
Read map: cpce RPROF of the gate and all 36 sessions/cov replays on b057d9c (all IDENTICAL), unioned per byte; data
runs by label with the bytes read (scratch data_tools/inv.py, union.py); movable code blocks (blocks.py, compchk.py: a
label after an unconditional transfer up to the next one, no JR in or out).  Base: cb.py 79229 + 20796 = 100025;
segment bytes used (elite.lst: each segment's end before its zsid pad; scratch segfill.py) 78295; fixed data 19909;
gate POISON=0 60247.
| item | how | cb.py | real |
|---|---|---|---|
| 60_frame's layout pad after fzv_tab (never-executed loads + DS 110, kept for an old stq layout bug) | removed | -130 | -130 |
| zkinv (DKS5's 128-byte inverse of zkmap) | zdks scans zkmap with CPIR (first match, as the inverse held); SHIFT and CTRL, the keys DKS5 tests most (all 33K reads in the sessions), at once | -128 | -128 |
| mzXS/mzYS (512, an ALIGN 256 in 40_logic's code: 106 bytes of pad at b057d9c) | XDATA LX_0500: the link fills its pad | 0 | -106 (layout) |
| zxc/zxd (zxl's page tables, 512 bytes at &3800) | computed in zxl: screen page a = page - &40 gives (a:b) >> 3 + (&40 + (b AND 7) * 8) * 256, as the tables did; +4 NOPs a screen zxl (0.4/it in the gate); ZES1 likewise; &3800-&39FF is fixed RAM (AREAS) | (xt) | -512 fixed |
| szpt (256 bytes, 11 entries read: BDN/NDN are 0..4 OR bit 7, or &40 OR bit 7), szyp and szcol rows 192..255 | 22_raster3's table block reordered (szqx, szpt, szyp, szcol last) and its unread entries hold 14 small routines of the same raster code (moved whole, ;- lines stop link.py splitting the block there; each hole's end asserted); szcol's second page ends at row 191 | -428 | -428 |
| szm1t (szw_1/szk_1's masks, 4 pages, page 0 = r_lm) | r_lm + szm1t's pages 1..3 one fixed chunk (XDATA at B5 &9E00's place); r_rm is its own chunk, so the r_lm -> r_rm steps (INC B/H) load its page: +1 NOP each, ~5.3 NOPs/it (rzs) | -245 | -245 |
| link.py _dataspill | never spills a data chunk naming segment code (each DW of a code label became a 6-byte global far thunk in the runtime: B7c &8291's 29 entries overflowed it) | | |
Totals: cb.py 100025 -> 99272 (-753); segment bytes used 78295 -> 76727 (-1568, relayout included); fixed data
19909 -> 20038 in 512 more fixed RAM (still full: fixed code fills it); gate POISON=0 60250 (+3; zxl ~+4 and the
rzs/zpb r_rm loads ~+5 by count, the rest layout), live+POISON pass; farcheck 0 findings (670 far sites), --all 0
(1283); all 36 sessions/cov replays IDENTICAL.
Pitfall (cost a gate run): r_rm = r_lm + 256 was assumed by more than an INC B right after LD B,HIGH(r_lm): _SPAN's
zspan_1 and the step after its middle-byte run (rzs, zpb_s, zspan) take B from the caller.  Found with a cpce read
watch on szm1t's pages 1..3 (scratch data_cpce/cpce.c, RWATCH=lo:hi prints each new pc reading there): only szw_1,
szwx_1, szk_1 and szkx_1 may.  And: cpce without ELITE_ROOT runs /Users/ebenupton/elite_cpc/'s build, not this tree's.
Second step (same role, on 1a0f6c2):
| item | how | cb.py | real |
|---|---|---|---|
| dzSQT (NORM's sqrt guess, 192 bytes) | it is the meridian's pis_t (B7 &AE32, floor(sqrt(256 h)) for h = 64..255; asserted): NORM reads that (16-bit address arithmetic, no alignment); pis_t becomes fixed data (users in two segments) | -192 | -192 |
| r_rm | the page just below r_lm (one 1280-byte chunk: r_rm, r_lm, szm1t's pages 1..3): the r_lm -> r_rm steps are DEC B / DEC H (1 NOP, as the old INC) | -11 | -11; the ~5 NOPs/it back |
| page pads in code: 22_raster3's table block (DS (-$)&255: 134 bytes in step 1's layout, 254 in another) and 50_b4's dzm24t (ALIGN 64: 24..52) | link_tail: a code unit whose first instruction is the alignment is placed among the segment's aligned data where its pad is least, the pad filled as theirs (_AU; the unit ends at its first unconditional end). The table block starts its own piece (a label after the JP before it); dzm24 itself moved after its table | 0 | -158 here |
| szcae/szcao (4-aligned) | into the szyp hole's spare room at a multiple of 4; the ALIGN 4 goes | -4 | -4..-7 |
Totals of step 2: cb.py 99272 -> 99063 (-209); segment bytes used 76727 -> 76365 (-362); gate POISON=0 60243
(step 1 60250, base 60247), live+POISON pass; farcheck 0 findings (654 far sites), --all 0 (1284); all 36
sessions/cov IDENTICAL.  By annotation (PROF, gate): zxl 10.36 -> 11.22 NOPs/it; the r_lm -> r_rm steps cost as at
b057d9c; DKS5's CPIR 0.  Both steps against b057d9c: cb.py 100025 -> 99063 (-962), segment bytes 78295 -> 76365
(-1930), 512 bytes more fixed RAM, gate 60247 -> 60243.
Looked at and left (data):
- blueprint header bytes 3 and 16 (the edge data offset, unread since the edges went) as room for FC_DOTE/FC_DOTO (68
  bytes, read 0.03/it): the BBC overlaps ship data, e.g. the Splinter's 4 faces are bytes 8..23 of the Shuttle's header
  (byte 16 is read as a face visibility byte by LL9's face loop: czfl/czfxs1 in session mn1).  Any reuse of a
  blueprint byte must check every type's vertex and face ranges first.
- zrl/zrh entries 192..231 and 240..255 (56 each) are never read in the gate or the sessions (row 31, and the
  dashboard rows only gc_bl1's 232..239), but zrl has ~50 users (PIXEL, HLOIN, the flare probes, F_DSTAR ...) whose
  row range is not bounded below 192 by construction; not taken.
- the dashboard dot tables dt0E..dtsO (216 bytes, colour AND per-pixel mask) and zsm2 (256): derivable, but at
  NOPs the budget does not have (zsm2 ~80 NOPs/it); FC face normals (972 bytes) are not derivable exactly from the
  blueprint normals without a sqrt per face; the pirate types' FC tables differ from their originals only in ramps,
  but not by a function of the ramp (Cobra: 3 -> 6 and 3 -> 8).
- other exact duplicates in the image (scratch dups.py, pats.py): only blueprint vertex lists (Cobra/pirate 168,
  Python/pirate 66, asteroid/hermit 54: inline at XX0+20, not shareable), NA2%/NA% (the commander, a compared
  region) and the per-bank row-31 copies.

## Cold code: bank stubs gone, liveness peepholes, dead code (role cold, 11 December 2026, on master b057d9c)
Brief: shrink the code the gate runs rarely or never (docked screens, market, equip, charts, disc, title, missions,
launch/dock) by hand. The cold UI code was already written for size (2.3-2.5 bytes per 6502 instruction), so the
yield is in the glue around it and in what a liveness analysis can prove dead.
| step | bytes (cb.py code) | gate POISON=0 |
|---|---|---|
| master b057d9c | 79229 | 60247 |
| 1. STUBS4 (M 209D-22B6, 57 stubs: to4, a B4/M routine, to7) gone: the 183 B7c call sites call the routines straight; DETOK's JMTB entries by LALIAS; only FRCE's jump stub left | 78881 (-348) | 60248 |
| 2. STUBS7's to7 is dead: gmto7x leaves only to4 as the return address; the jump stubs into B7c (BAY, 946B), NEWBRK's getzp/DOSNMI stubs and TT27's DOXC stub (LD (XC),A and to4 in line) gone; 70_cold calls G_HANG0/G_HANGAR/G_HLL9 itself (hang0/hangf/hall9 JMPs gone) | 78831 (-50) | 60253 |
| 3. czosc (getzp, DOSCLI, getzp for the four disc commands), f_sight's two K-mode trampolines lose a dead LD A,(tA) : INC A : DEC A, MA's NWSHP test and SOLAR's AND without the carry dance (carry dead: z80flow) | 78799 (-32) | 60251 |
| 4. z80flow findings on lines run < 0.01/iter in 70_cold, 72_gM, 57_gB4a/b/c: dead instructions (6502 exit registers no caller reads), no-ops, LD HL,0x00nn -> LD L,nn where H is known (numeric operands only: a label's page can move), LD A,0 -> XOR A with the flags dead, a never-taken JR | 78677 (-122) | 60246 |
| 5. gmto7x and to4 (zto4) in the runtime (13 bytes; 65 free after): the 16 single-use tail-jump stubs into B7c become CALL gmto7x : @J t at the site (the same stack as the stub's), 10 single-use call stubs with no return drop in t become @C t : CALL zto4; MA's ASL : SEC : ROR INWK+31 / INWK+36 as SET 7,(HL) where no flag is live after (4 of 6) | 78574 (-103) | 60235 |
| 6. dead code (tools/zreach.py): WPLS (B4 9DB1, the 6502's sun line heap: the sun is native), JMP BAY at 915A, setints' RTS at 8028, DA7's BIT skip at M 7598 | 78504 (-70) | 60235 |
| farcheck --all: six step-4 partial loads read H after a call that a layout could make far (CHPR's RR4 tail, LB4_9ED6's and LM_3BBC's entries, TT11/BPRNT after TT26): back to LD HL,nn | 78510 (+6) | 60235 (live+POISON run) |
Totals: cb.py code 79229 -> 78510 (-719), data 20796 (same); runtime +13 (65 bytes free). Gate POISON=0 60247 ->
60235, live+POISON pass; farcheck and farcheck --all 0 findings.
- &F4 (the BBC's ROM-bank copy) is read only by the save/restore pairs (G_CHAR/G_DELCHAR/G_CLRTEXT, TTX66M), never by
  the interrupt or the CPC runtime, and the gate/sessions compare it only at MLOOP. B7c code is entered only through
  a STUBS7 stub (whose to4 rewrites &F4 on the way out) and reaches the main loop only through that return or FRCE's
  jump stub (to4), so neither to7 nor the to4/to7 pair around a B7c -> B4/M call is observable. STUBS7's to4 stays
  (B4 callers may hold &F4 = 6 after a frame trampoline). A stub whose t drops its own return address (POP / zdrop
  in t itself) is not inlined as @C t : CALL zto4 (the drop would land in the caller's frame); the tail form keeps
  the stub's stack exactly. Drops deeper down (H_DEL dropping CHPR's frame) are inside t either way.
- z80flow (tools/z80flow): `z80flow.py findings` lists dead_insn / noop / redundant_load / ld0_xor with the source line;
  a script applied those whose source line text equals the instruction (one edit per line, every instance flagged)
  and the byte count checked against the expectation. Not applied: 11_disc (z80flow decodes ports by the high byte;
  the FDC's &FB7E/&FB7F differ in the low byte, so its "dead INC C" is live), partial loads with a label operand,
  lines in other roles' hot files (left for a later pass: ~330 bytes of findings on lines run < 0.01/iter there).
- Sessions replayed IDENTICAL (state + both framebuffers, own live masks): step 1 build: pt3 dd1 mk1 eq1 eq2 px3 md1
  pc1 pn1 tr1 pm1 dj1 sv2 dm5 py1 dm7 pr1 cr2 kc3 mf1 ps1 pb1 px1 dn1 (24); final build: see the next entry.
Second pass (same role, same day):
| step | bytes (cb.py code) | gate POISON=0 |
|---|---|---|
| 7. gmto7s (SCF : gmto7x, TT102's 11 screen keys), TT102's 'O' key (TT103, ping, TT103) and SIGHT's two TT15 calls with one to4 at the end (stubs 2028, 2076 gone), second-round findings and INC A : DEC A -> OR A where only Z/S are live (70_cold, 72_gM, 57_gB4*) | 78462 (-48) | 60246 |
| 9. fix: nine partial loads (LD L,nn / LD C,nn trusting H / B) back to LD HL,nn / LD BC,nn: TACTICS' LM_75EF head and gmtn4 (farcheck --all: reached by G far jumps in commit 7's layout), and seven more whose H/B the forward analysis of the new build no longer knows (scratchpad lowchk.py: every LD r,LOW(n) left has its high register known = HIGH(n)) | 78471 (+9) | 60235 (live+POISON pass, farcheck 0 and --all 0) |
- Lessons: (1) z80flow's "H already holds" is for one layout's near/far mix: farcheck --all and a re-run of the forward
  analysis on the new build are the checks. (2) Findings are not jointly valid: a value finding ("D already 0") can
  rest on an instruction another finding deletes as dead ("LD D,B": dead because D is reloaded by the very load the
  value finding shortens). Apply one kind per pass (dead deletions are jointly safe; value-based ones are not), then
  re-analyse. A batch over the other roles' files (step 8, -263 bytes by count) failed exactly so: iteration 0 (54_b4y's
  LB4_9A5D copy set-up), 648 (31/32 planet) and 1295 (wild PC); it was dropped, and 22_raster3/51_b4dials refuse such
  edits anyway (template asserts). Redo per kind and per file, with re-analysis between passes.
- Sessions replayed IDENTICAL on the step-6 build (commit 8535741, frozen): all 36 sessions/cov sessions (cr2 cr3 cs2
  dd1 dj1 dm4 dm5 dm7 dn1 eq1 eq2 kc2 kc3 md1 mf1 mk1 mn1 mn2 pb1 pb2 pc1 pl1 pm1 pn1 pn2 pr1 ps1 ps2 pt3 px1 px3 py1 sc1
  sv1 sv2 tr1).
| 10. a dead-only pass over the other files also failed at iteration 0, and 54_b4y alone reproduces it (its LD D,B /
LD B,0 / LD C,&FF restorations of the B = D = 0 convention after LDIR, "dead" by z80flow): z80flow's dead_insn is not
sound for those, so three such deletions of mine were put back too (r7_rowrep's LD D,B after LDDR, 72_gM's LD D,0
before RET NC and gmdal6's LD B,0) | 78476 (+5) | 60235 (live+POISON pass, farcheck 0 and --all 0) |
- Worth a look by whoever owns tools/z80flow: why LD D,B / LD B,0 after LDIR/LDDR in 54_b4y (B4 9A5D's copy set-up,
  LL41's tail) are reported dead. Until then, keep B/D zeroing out of any automatic edit.
- Sessions on the final build (commit 0c37779's tree, frozen): cr3 cs2 dd1 dj1 dm7 eq1 eq2 kc3 md1 mk1 mn1 pc1 pm1 pr1 pt3 px3 sv2 tr1 IDENTICAL (18); the last step only puts three B/D zeroings back.
Final: cb.py code 79229 -> 78476 (-753), data 20796 (same), runtime +14 (gmto7s/gmto7x/zto4); gate POISON=0 60247 -> 60235.
Left: the z80flow findings in the other roles (~260 bytes by count) need a sound dead/value pass per kind and file; the
remaining STUBS7 stubs (SVE 1F5C, RES2 1F80 x2, TT162 2088) and FRCE's jump stub; TT102's 0x86 key keeps a redundant
CALL zto4 (3 bytes); the cold UI code proper is at ~2.3 bytes per 6502 instruction, its next gains are structural.
## Speed headroom, 11 December 2026 (role speed, on master b057d9c)
Gate POISON=0 60247 -> 59893 (-354; 407 NOPs under 60,300), live+POISON pass, farcheck 0 / --all 0 at every step;
cb.py code 79229 -> 79051 (-178), data 20796 (same).  Every change but the last saves bytes as well as cycles; the
last costs 5 bytes for 18 NOPs.  Merged with master 636f5a9 (data and cold-code roles): gate POISON=0
60239 (master) -> 59891 (-348; 409 under 60,300), cb.py code 76234 -> 76056 (-178), data 22076.
Method: flight-only profiles (cpce PROFFLIGHT=1 with PROF/PROFCNT: ticks only between consecutive TT100s, so the
sum is the gate's NOPs/iter; the old full-run profile carries ~3% title/launch time, e.g. WSCAN's 390 NOPs), per
instruction annotation of elite.lst, and a dead-store census (cpce DSTORE=prefix, below).
| change | NOPs/iter (gate, in order) |
|---|---|
| stardust lz_body: LD L,(IX+84) (A was dead); czmadd: no LD A,D after msub (A = D) | -20 (both, first gate) |
| czcv5p/czcv5s (MVS5 pairs): \|x\|>>4 on the stack instead of IY, x' takes its place (EX (SP),HL) and comes back in DE, y' in HL: call site LD (y),HL : LD (x),DE, no czcvx | |
| MVEIT rot: bzmt6 returns (P+2 P+1) in HL, three LD HL,(13) dropped | -87 with the above |
| dead ZP scratch stores (DSTORE: never read before rewritten, or dead at the snapshot, in all 9937 flight iterations; ZP temporaries only, each checked by hand for other readers): rzdw R_XL/R_XR, bzta2's shifted K3 (TAS2), MV40's K, SPS2's P, LL48's XX15+3/4, SCAN's X1/Y1 x2 and Y2 | -87 |
| szm_nz: L = C throughout (the three _ndx/_bdx LD L,C); stqo<k>: LD B,A / LD A,B (stqoG sets B) | -17 |
| T_STARERASE: POP-read record list (DI, SP = list: POP DE : LD (DE),A, 5 NOPs a record, was 8; SPOK LX_0240/LX_0300; <= ~40 records, ~220 NOPs with interrupts off at worst, zm1_inf's copy ~170); szq{1,2,3}c heads keep szm_spc's L = C | -68 |
| JP cc -> JR cc (often untaken): zk_top loop, zqu1, MVS5 call sites, MVEIT bzq0, _czstep zero rat, _FROW | -14 |
| planet zpast never read: its three stores dropped | -7 |
| dzm24 takes A = 2m: the callers' ADD A,A of \|rat\| is also their zero test (was AND 0x7F), no ADD A,A in dzm24 | -13 |
| czv4 heads: LD A,(rat) : LD C,A : AND 0x7F : ... : XOR C (sign) instead of reloading the rate | -17 |
| bzmt1 takes HL = the sign byte (callers LD HL,co+2): no INC L : INC L | -6 |
| sz1_cf (the raster's no-clip head) moved in front of tzl, falling into it (no JP tzl, 11.5x/iter); szjc becomes a patched JP NZ (sz1_c / sz1_cf address: +1 NOP when not taken, 17x/iter); its exits through local trampolines (tz_d2f, tz_d1) | -18 (+5 bytes) |
Round 2 (master 60566f7, hot code only): gate POISON=0 59891 -> 59852 (-39), cb.py code 76056 -> 76057 (+1).  Tried and
rejected: r_wclear by PUSH with interrupts off (~180 NOPs; -15 at the gate) desyncs every cov replay at its title
(iteration 11-900: 'want K got M'): probably the late interrupts moving the frame count the title waits on.  Keep DI windows
short; T_STARERASE's (~110 typical) and zm1_inf's (~170) replay IDENTICAL.
| change | NOPs/iter | bytes |
|---|---|---|
| dzm24's table at page offset 2 (its unit starts ALIGN 256,0 : DB 0,0; link_tail places it like the other aligned units, pad filled; link.py sizes ALIGN 256 as 2, not as a DS's 255), so L = 2m indexes it with no ADD A,LOW | -14 (with the next) | +1 |
| czmadd, negative target: the sign bit rides through msub (DE = &8000 + \|t\| - p: bit 7 set iff \|t\| >= p; &8000 -> +0; else -DE AND &7FFF): no RES 7,D / SET 7,D, 10 NOPs a hot exit instead of 14 (6.7x/iter) | -25 | 0 |
Measured, not reducible: the frame wait (gbf_f2, LM_22B8) is 486 NOPs/iter in flight, all in ~5% of iterations
(light ones whose logic finishes before the previous flip; waits up to a frame).  Far calls ~300 NOPs/iter in all
(the 1/iter frame-level ones).  tools/relayout.sh on this tree overflows the runtime (NO ROOM, -82 bytes); on master
it gave +190, so callw.txt is unchanged.  Interrupts ~600 NOPs/iter (zirq1/zirq5 CRTC writes are minimal; the three
empty handlers cost 17 each).
DSTORE=prefix (emu/cpce.c, any run): per writer (seg<<16|pc) prefix.w = bytes written in flight, prefix.d = bytes
overwritten before any read or dead (gate mask) at the next snapshot, prefix.r = the last reader of a live write
(key+1, then its iteration).  A writer with d == w is a candidate: only ZP temporaries were taken, since a store
dead in the gate may still be read in other views (e.g. RAT2 (146) by LM_3E62 for QQ11 <> 0; Q (121) by LL5 once
in 10000 iterations).  Remaining 100%-dead stores not taken (state or subroutine results, need a reader audit):
COL (0x11) x3, LAS (90), LSP (93), RAT2 (146) x5, 0x0CC7/0x0CCC/0x0CC5 (scanner), T1 (6), T (124), P+1 (13).
Left (priced): the planet
pairs reordered so x' feeds the next pair (~-12); zCj as patched JR (~-5); dzm24 through two tables 256 apart
(done another way in round 2: page offset 2 inside its own aligned unit; an XDATA chunk landed in another segment), empty interrupt handlers by
I-register vector pages (~-9, needs free words at xxFF in fixed RAM).

## Warm flight code for size, 11 December 2026 (role warm, on master b057d9c)
Target: segment code run ~0.01-10 times per gate iteration, by hand, with almost no cycle headroom (gate 60,247
POISON=0 against 60,300): cycle-neutral or cycle-saving cuts first, any cycle cost paid in the same branch. Fresh
PROF/PROFCNT of b057d9c; tools in the warm_ scratch dirs (per-instruction heat, warm-band runs, JP-to-JP / CALL-RET /
pair-move peepholes, "free" tail merges: a repeat entered only by its label, so its jumps can go to another copy).
What the survey found: the warm band is ground thin.  Exact repeats left are ~200 bytes of small idioms; "free"
merges ~130 bytes; the remaining fat is unrolled or macro-repeated code priced at 5-15 B/NOP (planet tilt's triple
unroll, the dials' per-bar heads, raster store runs: those are hot code's), and cold paths inside speed-written
routines (22_raster3's rzq/rzp/rzput, 0.9K never run in the gate: raster, left to the hot side).
| change (cb.py code bytes, in order) | bytes | NOPs/iter (annotation) |
|---|---|---|
| LOIN's X-major loops (54_b4y): the four unrolled phases (SMC masks) of each of up/down as one loop, the mask rotating in B (RRC B, phase 3's carry steps the byte); phase 3 keeps the 6502's order (S and y step before the count test); DOWN's R = 0 first step (SCF : ADC) a separate entry; masks/entries helpers gone | -230 | +7.0 (~2 pixels/iter) |
| jumps to jumps (zero bytes): bzMV3's @J M LB4_B83A -> bzmv40 (2.0/iter), czCQn45z's @J LB4_9A15 -> czCYcomp, MV40's MVT3 exits JP straight to cze2 (_czstep direct=), RDKEY's @C LB4_BAD5 -> zfill; the two 6502 stubs emptied | -6 | -14 |
| dzcpc (54_b4y DOT) = bzqcpd (51_b4dials), same segment: one copy (raw CALL binds the units) | -31 | 0 |
| WPLS (B4 9DB1, 54_b4y): no caller in the port (PL2 and PLF3M3 treat it as an RTS): dropped | -63 | 0 |
| f_proj's CALL @FLM_240C@ : RET -> JP | -1 | -0.8 |
| LL9 face loop (50_b4): XX15 = XX12 copy shared by LL9's head, the last-visible-face exit (czfxf) and the XX17 < 4 path (bzcp6, word moves); FMLTU x3 and LL94's LL38 x3 of the XX17 < 4 path as subroutines bzfmlb / bzovl (bzfov drops the return address) | -185 | +6.7 (0.2 faces/iter) |
| byte pairs through A as 16-bit moves: MV40 (LD (149),DE; MVT3's zero path LD DE,(x)), pc_circ's PM_SY/PM_INV (LD (..),BC), pf_hold's B5A0 copy and zero test (LD HL : LD (..),HL : LD A,L : OR H) | -27 | -12 |
| MVT3's rare borrow (3 copies, 0.15/iter) as czneg3; DOT's two @ACC clr tails as one (dzdtx); SCAN's row-up step bzrow (2 copies, 0.15/iter); LOIN's two log ratios as dzlg | -66 | +2.5 |
Totals: cb.py code 79229 -> 78613 (-616), data 20796 (same).  Gate POISON=0 60247 -> 60214 (-33), live+POISON pass;
farcheck 0 findings in both modes.  Sessions replayed IDENTICAL (own live masks): cr2 dm4 dd1 dm5 mf1 eq1 px3 sv2 on the
build with the LOIN loop, jumps, dzcpc and WPLS rows; dm7 kc2 pt3 sc1 mn1 pn2 dj1 md1 on the build with all but the
last row.
Second round (on 0eb852b):
| change | bytes | NOPs/iter |
|---|---|---|
| LOIN's first-step quirks (RIGHT from line 0, DOWN from phase 0: the 6502 adds 1 at the first S step) as S = 129 in the plain loops (128 + 1 cannot carry, so S + Q + 1 = (S + 1) + Q with the same carry), 128 kept when the line ends before that step (no SWAP and a one-step count); the dzLr0 / dzLq0d first-pixel copies gone | -65 | +0.3 |
| DIALS bars: the colour/length check of a changed bar dropped (bzqdil makes the same test and skips an unchanged bar; only g4s_dfix's full passes, when the flash colour E changes, pay for it); (6,2,2) and (240,3,3) bars by a shared czdlK | -218 | ~-1 (gate) |
| planet crossings (30_planet): &1AC0 + L by JR NC : INC H where H = &1A already (zp3/zp3m x3, ztdb/ztub HL and DE) | -20 | -2 |
| LL9's JMP PLANET (B4 AB74) dropped: the LL9 head's @J NZ goes to PLANET (2.0/iter); f_flt's first exit @J Z straight to LB6_9433 | -2 | -9 |
| DIALS bar sources cached in the bar's own CP operand (gr<i>): an unchanged source skips the bar before its shifts, clamp and DILQ compare (9 NOPs, was 18-24, ten bars at 1/iter); g4s_dfix's full passes (and the first pass) turn those JRs off (g4s_dr<i>) | +150 | -118 |
Gate POISON=0 60214 -> 60079 (-135), live+POISON pass.
Third round (on 81b1ee4):
| change | bytes | NOPs/iter |
|---|---|---|
| f_sight's eight R_WR checks (fzsg_wc0..7) as one, back to the row's fzsg_wb<K> by a patched JR (K = (L + 4) AND 7; the row blocks are 6 bytes) | -59 | +2.5 |
| DIALS roll and pitch markers: (ALP1 ALP2) / (BET2 BET1) cached in two CP operands (gm1/gm2), turned off with the bars' for full passes | +49 | ~-40 |
| DIALS energy banks: ENERGY cached (gen); unchanged, the four bank bars are skipped at once (JP Z to czCQn21); g4s_dfix makes the compare fail by storing NOT ENERGY | +15 | ~-30 |
| LOIN's Y-major RIGHT and LEFT loops as one: RRC B / RLC B and INC HL / DEC HL patched per line | -19 | +0.7 |
Gate POISON=0 60079 -> 60009 (-70), live+POISON pass.
Not taken: pf_tilt's y <> 0 components (31_planet2, three copies) as one routine (IY = pm_sg + i, y and k2 patched
in): 681 -> 484 bytes for +46.9 NOPs/iter by annotation (4.2 B/NOP, under the 5 B/NOP rule); LOIN's X-major
up/down loops as one (~7 B/NOP, ~40 bytes); BPRNT's three 5-byte shifts as a subroutine (~6, 20 bytes); czv4's -0
fix-ups as loops (~3); LL48's nine log patches by a loop (~4-11 depending on the table form, SP tricks need DI).
Totals of the three rounds against b057d9c: cb.py code 79229 -> 78444 (-785), data 20796 (same); gate POISON=0
60247 -> 60009 (-238).  Merged with master 636f5a9 (cold and data grinds): cb.py code 76234 (master) -> 75512 (-722;
WPLS was dropped on both sides), data 22076 (same); gate POISON=0 60239 (master) -> 60017 (-222), live+POISON pass.
- Merge bug found and fixed (layout-dependent, master's code): DOSCLI (B7c 98E7, 11_disc) reads its OSCLI string
  through (E C), and its callers pass the address of a B7c parameter block (LB7c_97A6/97AC/97BE/97DE, 70_cold) that
  sits in their own segment, but czosc called DOSCLI (and was called) by @C: on master 636f5a9 DOSCLI happened to land in
  the blocks' segment (seg3), in the merged layout in seg4, where the far call mapped seg4 and DOSCLI copied that
  segment's bytes as the command: LOAD failed ("not a commander file", SVE's menu again: an extra RDKEY, sc1 and every
  session that loads a commander stopped at their first load, "event mismatch: want K got M"). Fix: czosc's three
  CALLs/one JP and its call of DOSCLI are plain CALL/JP (kzpart binds them with the callers and the blocks). The gate
  never loads a commander, and farcheck does not model a pointer into segment data passed in registers: a check for
  that class (addresses of segment data loaded into registers before a far call) would catch the next one.
  Done: farcheck's PTR rule (HACKING.md, Far-call check). With the fix reverted it reports the four czosc callers in
  --all (the default layout keeps czosc, DOSCLI and the blocks in seg3) and, in a layout forced with KZJOIN/KZDSPILL=0
  that puts DOSCLI in seg2, in plain mode too. --all now also covers near sites between code that is in fixed RAM in
  this layout, which found three more latent hazards, fixed: gmph1 -> gmdcs1 and gc_pu3 -> gc_pus pass H = 0 (plain
  CALL now; gmdcs1 was far in the reverted layout), and cz105b kept H across @C LB7c_86AE, a bare RET (its three
  calls dropped). Gate POISON=0 59662 -> 59677 (relayout noise), live+POISON pass, farcheck 0 findings both modes.
Left in the warm band (what the survey priced): the hot-side unrolls (R_STARPLOT's five copies, MVS4's same-sign
MACs, the raster store runs) at 4-10 B/NOP; 22_raster3's never-run rzq/rzp/rzput (0.9K, cold paths of a hot file);
pf_tilt as above; the far-call thunks (zd* ~25 NOPs a call at ~1/iter each: a speed lever for the partitioner).
More speed of the DIALS kind may be in other per-frame code whose inputs rarely change (the compass's SPS1/TAS2
vector, ~190 NOPs/iter, recomputed even when the planet has not moved relative to the ship).

## Speed headroom spent on size, 11 December 2026 (role trade, on master 68c1932)
Brief: buy segment bytes with the gate's headroom (master 59,662 POISON=0) at >= 5 bytes per NOP/iter, best first.
Priced by annotation (flight-only PROF/PROFCNT, PROFFLIGHT=1, of master 68c1932 and of each build: NOPs/iter of the
code under the changed labels) and by the gate total (relayout noise ~+-100).  Size: cb.py (code + data) and
link.log's real segment ends ("segs", after fixed-hole packing).
| change | cb.py bytes | NOPs/iter (annotation) | B/NOP |
|---|---|---|---|
| dashboard dot tables dt0E/dt0O/dt1E/dt1O/dtsE/dtsO (B4 &8A85, 216 bytes of fixed data, 6 x 36 by 4 * class + (x AND 3)) dropped: every entry is the class's colour byte (even / odd line) AND a pixel mask by x AND 3 (asserted from the BBC bytes).  SCAN (50_b4) keeps bzdt (30 bytes: m0, m1, ms by k, then the 9 classes' colour pairs) in its own segment: IX = bzdt + k, the two colours in C / D swapped after every line (dot and stick lines alternate parity), so the stick's lines lose their parity test (~-7 NOPs a stick line).  DOT (54_b4y) carries the 32 bytes it reads (classes 7, 8) as dzdt_t, IX displacements 0/8/16/24 | -164 (code +52, data -216) | +1.4 | ~115 |
| R_SETBUF (22_raster3 _szsetbuf): every slot's buffer-1 value is its buffer-0 value + 3 (asserted at assembly), so one run of stores serves both buffers: A = 3 * buffer + v, the value groups stepped by ADD A,(difference) (was a 153-byte run per buffer) | -153 | -2.0 | free |
| dzm24 m = 16..31 (50_b4): the 16 stubs (LD A,code : JR dzmmG) as a ladder of LD H,H at dzmmL + 31 - m: dzm24's JP (HL) leaves the target's low byte in A, so code = 248 + 16 LOW(dzmmL) - 16 A (mod 256), 4 ADD A,A, NEG, ADD (cpce stops on 4 NOPs in a row, hence LD H,H) | -41 (est.) | +1.0 | ~40 |
Commit 55198d6: cb.py 97410 -> 97077 (-333), segs sum 74737 -> 74118 (-619, layout included); gate POISON=0 59662 ->
59667, live+POISON pass, farcheck 0 (579 far sites) and --all 0 (1186).
| R_POLY's edge walker (60_frame _hzedge): chain A's and chain B's copies (~200 bytes each) as one subroutine hzp_e, CALLed from both chains; the chain's table (r_ta &1135 / r_tb &0F00) in a word hzp_tw set at each chain's start (one EX AF,AF' pair reads it, as chain A did), the ymax test's CP patched once (hzp_ym) and returned as Z; hzp_clc (the clipped set-up) emitted once with it | -179 | +16.5 | 10.8 |
Commit b5b11b1: cb.py 97077 -> 96898; gate POISON=0 59685 (master 59662: +23 for all four rows, ~515 under 60,200),
live+POISON pass, farcheck 0 (579) and --all 0 (1186).  Segment code ends (last code/data byte per segment, from
elite.lst): master 74419, after the first commit 74233, after the second 74057.
Sessions replayed IDENTICAL (own live masks): first commit's build: pt3 dm7 kc2 pn2 mn1 cr2 dd1 sc1 dm4 mf1;
second commit's build: cr3 px1 pb1 ps1 dm5 md1 dm7 kc3.
Tried / priced and left (under 5 B/NOP, or not mine):
- LOIN as one loop for both directions (my first step, on the old base): master's warm-grind LOIN was already smaller
  (576 bytes against 597), so dropped at the merge.  Its X-major up/down merge on master's form: ~50 bytes for ~13
  NOPs (~4).
- MALW's tail made twice (40_logic _mwtail, TYPE >= 0 and < 0): one copy with a TYPE sign test before the 224 checks
  saves ~112 bytes for ~25 NOPs (1.35 ships + 1.94 planet/sun passes an iteration at 7-8 NOPs): ~4.5.
- r_segw's four unrolled boundary blocks (21_raster2 _sgb, 0.4/iter): blocks 0-2 as a loop over the table page
  (patched LD H,n), block 3 apart: ~70 bytes for ~14 NOPs (~5, a hot-side file).
- zsm2 (21_raster2, 256 bytes): its value depends on x AND 3 only, but the star loop indexes it by x (LD A,(DE),
  2 NOPs); any 4-entry form costs ~+4-6 NOPs a star (~16 stars/iter): ~3.5.
- LL48's nine log patches by a shared log subroutine: ~37 bytes for ~70 NOPs; dzmm10 / dzmm8 as 2 x dzmm5 / dzmm4
  (+11 NOPs a call, ~0.4 calls/iter each): ~5 for ~20 bytes each; czscan_e by czspar (~40 bytes, but czspar writes
  Y2 (&4D), which czscan_e must leave alone when no czscan_d follows).
- Exact repeats in segment code (scratch trade_tools/reps.py, by source text and by shape): nothing left over ~60
  bytes outside the raster store runs and the per-pair MVS5 / LL48 patch blocks, whose parameters differ per copy.

## Ships, frame layer and planet files for size, 11 December 2026 (role shipsB6, on master 1a165b2)
Files: 64_gB6A 65_gB6B5 66_gB6S 67_gB6F 63_data 30_planet 31_planet2 32_planet3.  Base: cb.py 75032 + 21860, link
"segs" after fixed-hole packing 74231, gate POISON=0 59621.
What the files hold (elite.lst, by @ovr marker, a label not followed by a marker ending the run): 30_planet 4417 code
bytes, 67_gB6F 2722, 64_gB6A 1521, 66_gB6S 1502, 65_gB6B5 1470, 32_planet3 1409, 31_planet2 1273 (14.3K).  ROUND3's
"66_gB6S 9452 + 13.2K data" is the listing's attribution: the link puts the data chunks (and some thunk/table code)
after 66_gB6S's last piece, so a marker-to-marker count gives it all of them.  66_gB6S's own data is 9 bytes (the
flare's gbs_sx..gbs_lev).  What the 13.2K is: HZ ship blueprints 5.1K (fixed: LL9 and the frame layer read them),
B6 3.9K (the FC_ face tables 3.3K, read by 60_frame's face loop and lighting and 67_gB6F's f_ship/items; the frame
workspace F_HW, F_TM, ...), M 1.6K, B4 0.8K, B5 0.7K (the raster's per-row tables), the bank 1 hole streams 0.4K,
B7 0.4K.  None of it is 66_gB6S's.
In the gate everything in 64/65/66/67 runs under 0.3 times an iteration except F_FRAME's glue (f_ship 0.12, the
items 0.15, xok 0.34), so ship and frame code is cheap to trade there; the planet (30/31/32, ~11K NOPs/iter) is the
hot part.  Session coverage (cpca PROFCNT of the cov replays): R_FLARE runs in cr2 cs2 dm4 dm5 dm7 sv1 pt3, R_DISC2
only in sv1, f_winding and F_DSTAR in none of those replayed.
| change | cb.py bytes | NOPs/iter (annotation) |
|---|---|---|
| pf_tilt (31_planet2): the six qzN zero-component fix-ups (never run in the gate) gone: m = 0 goes the normal way, pm_sg / pm_nz by JR Z : LD A,&80 / AND C (C = sign, 0 or &80) | -90 | -3 |
| PC_ROWS' crossing insert (30_planet _zpn): each side's copy keeps zpn, zpn2, zp2m, zp1m (1-4 calls/iter); from a third crossing (zpn3, 0.2/iter a side) it calls zpnc's (exits RET / RET NC) and jumps to its exit | -120 | +3.4 |
| ztr's moved-rows copy (30_planet): the down and up loops (each ~75 bytes with the crossing copy) as one, its two row steps patched per call (DEC E : DEC L = &1D &2D, INC = &1C &2C) | -73 | +5.5 |
| ztslow's row loop (zqd1.. / zqu1.., ~100 bytes each, identical but the row step) as one, patched the same way | -112 | +1.6 |
| JP -> JR where in range (zk_dl/zkX/zkc/zslow, zf_0, the rowside's zput/zflip x 2 sides); pz_zvnr0's RLA (A = 0, carry clear: a no-op); 32_planet3's two OR A before SBC (carry already clear) and vztc21's dead LD B,0 | -19 | ~-7 |
| carry-clear OR A / SCF no-ops, H = 0 partial loads, dead LD D,B (64_gB6A x8, 67_gB6F x3, 65_gB6B5 x2, 66_gB6S x7) and the flare's ring/disc radius load hoisted (one load of fl_rad, the ring bit kept in E) | -30 | 0 (cold) |
Round 1 (da6b88a): cb.py 75032 -> 74588 (-444), data 21860 (same); segs 74231 -> 73626 (-605); gate POISON=0 59651
(base 59621; g1, the first two rows alone, gave 59617: the partition changed with the rest), live+POISON pass;
farcheck 0 findings (619 far sites), --all 0 (1315).  By annotation (flight PROF of base and round 1, NOPs/iter by
file): 30_planet 8548 -> 8551, 31_planet2 886 -> 883, 32_planet3 1651 -> 1648, 64/65/66 same, 67_gB6F 689 -> 685
(the frame wait): about -6 in all; the +30 at the gate is the layout's far calls.  Sessions replayed IDENTICAL (own
live masks, round 1's build): pt3 tr1 sv1 dm7 cs2 mf1 sv2 cr2 pn2 px3 dm5 kc2 sc1 dd1 md1 mn1 (16; sv1 runs the
ztslow loop, the zpn3 stub, R_DISC2 and the flare).
| round 2 | cb.py bytes | NOPs/iter |
|---|---|---|
| 67_gB6F items: gbf_lo/gbf_hi share LD A,(HL) : AND 15; gbf_i8 steps by INC HL, not PUSH/ADD 4/POP; gbf_i4 (a line item's two vertices into &0FC0..7) as a loop, L += 16 until it wraps | -14 | ~+0.1 |
| 66_gB6S: fh_rect's eight stores as four (LD (nn),HL); F_PDOT's R_COLE/R_COLO by LD (6),HL; fl_dcol's fl_n/fl_m likewise | -10 | 0 (cold) |
| 65_gB6B5 R_DISC2: d_a1-d_a0 / d_b0-d_b1 compares and C = d_y as three subroutines (gbr_k20 x4, gbr_k25 x3, gbr_cy x7) | -14 | 0 (cold; sv1) |
| 31_planet2's B7c DTL1 text: 72_gD2text's DETOK override (8106-8148) contains and pops it; the text went | 0 | 0 |
Round 2: cb.py 74588 -> 74550 (-38), segs 73626 -> 73668 (+42: seg5 packs 41 bytes worse); gate POISON=0 59649, live+POISON pass,
farcheck 0 (619) / --all 0 (1315); sessions replayed IDENTICAL on its build: tr1 sv1 dm7 eq2 kc2 dd1 cs2 cr2
(hangar, particles, flare, R_DISC2 in sv1, items).
| round 3 | cb.py bytes | NOPs/iter |
|---|---|---|
| pf_hold's six hold tests (31_planet2 qzhold): JP cc,qzo0 (the far "OR A : RET") -> JR cc to that exit moved in front of qzhold; its first SBC's OR A (carry clear from the CP's equality); PF_HOOK's JP C,qzh9 -> JR | -8 | -6 |
| ztr's eight in-range JP cc,zcmiss -> JR cc to a JP zcmiss stub before ztr (+3 NOPs on the rare miss); the merged ztslow loop's JP NC,zqab -> JR (3.5/iter) | -6 | -4 |
| f_char1's tail JP LB6_80F7 -> JR | -1 | 0 |
Round 3: cb.py 74550 -> 74535 (-15), segs 73668 -> 73667; gate POISON=0 59649 -> 59642.  All 36 sessions/cov replayed IDENTICAL on
round 3's build (own live masks).  Against master 1a165b2: cb.py code 75032 -> 74535 (-497), data 21860 (same), segs
74231 -> 73667 (-564); gate POISON=0 59621 -> 59642 (+21, the partition; my files' annotated NOPs/iter fell ~13).
Layout lottery (link.py / link_tail.py, not changed): the global far thunks F_<t> (6 bytes each; their number depends
on which segments a data table's DW targets land in, e.g. B7c LB7c_8291's DETOK jump table -> 57_gB4b's LB4_9747,
LM_74CF, LM_74CD) go into the largest hole left in [RTLIM, &2C00], else into the runtime, which has 16-22 bytes
spare.  The fixed-code packer leaves no hole in the layouts of this branch (base: 7 thunks in a hole at &2400), so
whenever kzpart picks the partition that separates that table from those targets (8 thunks) the link fails with NO
ROOM (-22).  Hit three times here: (1) dropping 63_data's B5 &9B00-&9B3F gap between R_S2L0 and R_S2L1 (64 bytes, read
only through gbr_bt's words now) and the unread &BDF1-&BDF4 high-byte table; (2) 67_gB6F's XX3 copy in gbf_iv and
fpo_ld (gbf_pl) as L/E += 16 loops (-24 bytes); each alone flips the partition.  That partition's segs are 284 bytes
smaller ([2327, 9596, 14670, 15751, 14411, 1475, 15195] against [3009, 11118, 12133, 14979, 14599, 2496, 15335]), so
the 22 bytes are worth finding: a link that keeps 6 x (far thunk count) free before packing fixed code would take
both (the edits are ready: scratch shipsB6_t/67_next.py, and the two DROPs with the XASSERT's 9A40/9B40 half removed).
## Flight logic, ship AI, lighting, dials and B4 for size, 11 December 2026 (role logicB4, on master 1a165b2)
Files: 40_logic 43_logic4 45_hot 50_b4 51_b4dials 52_b4light 53_b4misc 54_b4y 56_dockit 57_gB4a/b/c (~25K of code).
Method: tools/z80flow findings on these files, each read and applied by hand, one kind per pass and re-run after each
batch (a removal exposes the next: DSEG's whole exit computation went that way); JP -> JR only to a label in the same
override (a JR across a split point makes link.py keep the pieces together; out of range fails to assemble); LD rr,nn
-> LD r,n only where the high byte is set locally (never across an @C or an entry label).  Priced by flight-only
PROF/PROFCNT of each build (ticks / 3.637 = NOPs); every sessions/cov session replayed once with PROFCNT on the base
build (scratch logicB4_tools/covrun.sh) to know which sessions run each edited path (zmw_15 runs only in mf1, the
LM_237F trampoline only in dd1 and dm5, MVT3 not in the gate but ~40K times in kc2).
| change | bytes | NOPs/iter |
|---|---|---|
| z80flow dead instructions / no-ops / JP -> JR (three rounds): MAD/ADD/MU8's SCF exits (carry dead at every caller: the two-exit tails merge), MULT1's zmu10, RRL1's and CHPR's dead exit loads, TAS3/TIS3/hk/hls dead C/E/A loads, BPRNT copies' LD C,255, LL9/LL48 _xy no-op OR A, stardust _rot and LOIN JP -> JR, two bank trampolines' dead A save (per instance), LL17's E, PROJ's Y (B/D zeroing and anything after an LDIR left out here: z80flow is unsound there) | ~-150 | ~-15 |
| roll/pitch (43_logic4): one path for both signs of each, the sign by OR L / OR B where the carry is dead (z80flow: the pitch's SCFs are dead), the roll's sign merged after the pitch's ADC has read the roll's carry | -59 | +2.5 |
| DIALS: the clamp after three SRLs (A <= 31) dropped from the cached bars; g4s_dfix/g4s_dfr as one loop over a table of (operand, offset); DSEG's exit (the 6502's leftover A/E, &CBC) and bzqdil2's clamp (both callers clamp) dropped; dead C/E/A loads | -160 | -30 |
| f_gkeep/f_gback: INWK+0..8 by LDIR, INWK+31 through the pointer LDIR leaves (f_gback keeps C in A: live after) | -36 | +3.6 |
| LL17 (AC32): XX16's 18-byte copy as three LDIRs, XX18 = XX1 as one | -50 | +6 |
| DVID4 (B4 9407): the 8 steps as a DJNZ loop, Q in C (one RLA too many, undone by RRA) | -43 | +4 |
| ls_seed: the three axes' divides and signs by one loop (IX: LVL/LVH and sign, IY: the high byte) | -25 | +1 |
| MAC1 (M 32CC, only from the kill path's LM_32A2): jumps into MA15's FAROF/MA27 tail (nz15m, which now loads HL itself) | -33 | +1.4 |
| CHPR's two @ACC set 4 and LOIN's set/clr 6 wrapper by the runtime's zacc_set/clr (cold: 0.02 and 0.05/iter) | -52 | +4 |
| SCAN's two exits share one tail (the carry set or cleared before it; the ACCCON clear keeps F) | -24 | +0.8 |
| MALW/MALC RET stubs, SQUA's AND, PLF3M3's and RTS2's RETs (no caller: zreach) | -5 | 0 |
| ships' pitch-group MVS5 (ool, 0.03/iter): its three out-of-line calls as a loop | -21 | +1 |
| BPRNT's K += XX15 as a DJNZ loop | -8 | +0.5 |
| LL48's nine and the face loop's three log patches through bzlogk (L = A; A, L = logL hi/lo; bzlogk itself 19 NOPs/iter) | -63 | ~+10 |
Totals (commit 1): cb.py code 75032 -> 74331 (-701), data 21860 (same); segs (after fixed-hole packing) 74231 -> 73457.
Gate POISON=0 59621 -> 59639 (relayout noise: the code in these files is -53 NOPs/iter by annotation, the rest of the
build +71, far calls and frame waits moved by the new layout), live+POISON pass, farcheck 0 / --all 0 at every step.  Sessions replayed IDENTICAL (own live masks): step builds
s1: dd1 dm5 kc2 cr2 cr3; s3: dd1 kc2 dm7 pt3 mn1 sc1; s4: mf1 cr2 md1 eq1 kc3 pb1; s5 (this commit): dn1 px1 ps1 sv2 tr1 dd1.
Second batch (on f139888):
| change | bytes | NOPs/iter |
|---|---|---|
| B/D zeroing that z80flow finds dead, only where the gate runs it (>= 0.03/iter) and never after an LDIR/LDDR: the dials' exits and DOT calls (czCYd1/d2/c1/c2, bzqdl9/bzqd29/bzqds9, czCQdr2, czCQn45z), lv_rot's exit, MVEIT's two LD D,0 before MV45 (which loads D at once), bzta3's B/D = H, LL51's (A865) X/Y exit, DVIDT's LD BC,0, LL41's dzl90 exit (its XOR A too), rp_mul16's LD B,A | -56 | ~-10 |
| MALW's TYPE < 0 tail shares the other tail's rare exits (zmw_r/3e/scan/15, the HITCH call): it now sits right after them (JR range) and zmw_neg's copy loops follow it, back by JP (+3 NOPs on the 1.06/iter zmw_pl path) | -41 | +3 |
| bzm5c: the out-of-line MVS5 (LM_3E62) for one pair, BC DE HL IX IY kept, for the three QQ11 <> 0 pairs and the ships' pitch-group loop (X/Y stepped in HL) | -38 | +0.3 |
| LL118 (CLIP's clamps, cold): x < 0 / x > 255 and y < 0 / y > 191 each share one step, the clamp value from the sign of H kept on the stack (the callers read no flags) | -28 | 0 |
| INC A : DEC A -> OR A where z80flow finds the carry dead (5 sites; a batch z80flow script checks every INC A : DEC A in these files) | -5 | -2 |
Totals (commit 2): cb.py code 74331 -> 74184 (-147; -848 against master), data same; segs 73457 -> 73418.  Gate
POISON=0 59639 -> 59620 (59620 at each of the three step builds), live+POISON pass, farcheck 0 / --all 0 at every step.  Sessions
IDENTICAL: B/D build: cr3 dm4 kc2 mk1 pl1 pm1 py1 pn2 eq2 dj1 cs2 pr1; MALW/bzm5c/LL118 build: mf1 cr2 md1 kc3 dm7 sc1
(mf1, pn2 and py1 are the only sessions that run the QQ11 <> 0 MVS5 pairs and MALW's zmw_15 exits); final build:
pn2 py1 mf1 dd1 cs2 px3.
Checked and left: every EX AF,AF' pair in these files guards a live carry (batch check); TT102's nine "CALL gmto7s :
far @J" dispatches (13 bytes each) need a far jump through a table, which the link does not offer; MVT3 (40_logic,
not in the gate, ~40K calls in kc2) rewritten compactly is ~-22 bytes only (left); LL48/MVS5's planet pair heads by
loops cost 20+ NOPs a pair; dzs2t (DVID4 by 20, 128 bytes) is 0.7 B/NOP; the never-run paths left (session union of
all 36 cov sessions + the gate): the GFORCE stardust (mzs_g1/lz_fb/lz_qq/LM_39AF, ~120 bytes), WPL1/WP2 (gbl1/gbl2,
59), LM_3BCD (43), FREEZE's keys, CHPR's scroll: already compact.
Third batch (z80flow round 4, after the B/D pass): czCQn45z's LD BC,5 and bzll84's LD B,0 (never run in any session)
now dead; MALW's LDIR path back to zmw_donen in JR range; LD HL,n -> LD L,n where H is set in the same routine on every
path (MALW's two LD HL,156 after LD HL,133; MAD's zadd1 and zmu8b, 1.1/iter): cb.py code 74184 -> 74174 (-10; -858
against master), ~-4 NOPs/iter.  Gate POISON=0 59616, live+POISON pass, farcheck 0 / --all 0; dm5 pt3 kc3 sv1 pb2 pc1
IDENTICAL.  All three commits against master 1a165b2: cb.py code 75032 -> 74174 (-858), data 21860 (same), segs
74231 -> 73410; gate POISON=0 59621 -> 59616; the code in these files -82 NOPs/iter by annotation (51_b4dials -48,
52_b4light -12, 45_hot -10, 54_b4y -5, 50_b4 -4), so none of the role's 150-NOP budget is spent.

## The runtime-overflow retry in link.py and the three blocked shipsB6 changes, 11 December 2026 (role shipsB6, on 9d9f4eb)
link.py: the global far thunks F_<t> (6 bytes each) go into a low-RAM hole or else into the runtime (must end by
RTLIM); their number depends on the partition and is known only after link_tail's first pass, while _fixcode and
_dataspill have already filled every hole, so a partition that needed a few more thunks failed with NO ROOM runtime.
Now, when the final pass's runtime ends past RTLIM, link.py re-runs itself (os.execv, at most 3 times) with KZFRES =
the overflow (accumulated): before _fixcode it raises the bottom of the low code area's lowest hole (it starts at
RTMIN after _rtcompact) by KZFRES bytes, so fixed code and spilled data leave that room to the runtime.  Nothing
changes for a layout that fits (KZFRES 0: one run, as before).  Tested on the round-2 tree with 67_gB6F's two loops
(the partition that failed by 22): "linking again with KZFRES 22", 3967 bytes of fixed code instead of 3984, runtime
end 0x2316 limit 0x2316, gate live+POISON 10000 iterations clean (59625).  HACKING.md "Runtime room" notes it.
Landed with it:
| change | cb.py bytes |
|---|---|
| 67_gB6F: gbf_iv's XX3 copy and fpo_ld (gbf_pl) as E/L += 16 loops (until the low byte wraps) | -33 code |
| 63_data: B5 &9B00-&9BFF dropped (the 64-byte gap after R_S2L0 and R_S2L1 itself; R_S2L1 is 65_gB6B5's XDATA gbr_s2l1, 192 bytes of fixed data, reached through gbr_bt only), the unread &BDF1-&BDF4 high-byte table dropped; XASSERT keeps only LOW(R_S2R0) = LOW(R_S2R1).  Dropping only the gap moves LB5_9B40 off its BBC address, and _dssplit then leaves the whole chunk from &99C9 uncut (DS runs included): +186 data bytes | -68 data |
cb.py code 74535 -> 74502, data 21860 -> 21792; segs 73667 -> 73627 (yet another partition: this one fits with 36
bytes spare, no retry); gate POISON=0 59642 -> 59635, live+POISON pass; farcheck 0 findings both modes; all 36 sessions/cov IDENTICAL.
## Cold code R3: a byte-code interpreter for the docked screens, priced on a pilot (role cold, 11 December 2026, on master 1a165b2)
Brief: try a compact hand-written threaded interpreter for the cold UI code (70_cold), price it on one screen first.
Survey first (scratch coldR3_w/runs.py, vmest.py, over the override text):
- Straight print runs only (LD A,n : @C TT27/DETOK/TT26/spc..., XC/COL set-ups, SCF), with 1-byte ops for the eight
  busiest print targets: 69 bytes gross over 70_cold + 72_gM + 57_gB4* before any interpreter. The runs are short
  (the longest saves 7): the screens interleave tests and computed arguments (gT found the same, 91).
- A full byte-code VM that also takes the tests, loads and stores: Z80 code here is already near 6502 density (70_cold's
  ranges: 6379 6502 bytes, 6939 Z80), so the gain is the calls (3 -> 1 byte), page-0/page-&0C operands (3 -> 2),
  fused LDA #n : JSR (5 -> 2) and flag-setting loads (LD A,(n) : INC A : DEC A -> 2). Estimate ~20% of the code.
Pilot built (branch coldR3-vm-pilot, commit e7a23bb, NOT merged): zv in 70_cold, TT219/gnum/TT208/TT210/TT213
(B7c 8968-8B8C, the most call-dense block) in byte code.
- Design: the VM state is the 6502 convention (A, X = C, Y = E, carry, S/Z; B = D = 0), pc in HL' while dispatching,
  then on the stack under zvpop, so an op that needs no operand ends in RET and a call stub is @C t : RET (4 bytes, or
  7 when the link uses the kzt form). Ops = (entry - zvbase)/2 (ALIGN 2,0 before every entry: a 512-byte entry
  window with no page alignment, so the link places it freely). Branches: signed 8-bit offsets (DB vJZ,l-$-1;
  sjasmplus does not complain when one is out of range: scratch coldR3_w/chkbr.py checks them, and caught three).
  vN1/vN2 run the Z80 instruction written in line after them (an SMC slot). Native entries are CALL zv : byte code.
- Constraints met on the way: the interpreter must share a segment with every script it reads (CALL zv binds them);
  F_ thunks from fixed RAM are unaffordable (the runtime is full); "@J t" in a stub binds t into the VM's segment
  (kzpart's _far_ok needs a 6502 label at the site), so stubs are @C t : RET; EQU lines in override text are indented
  by x6z (written as 'vX EQU expr ;:' so they stay in column 0); a relayout of the pilot once added a global far
  thunk and its zfarS6 (22 bytes) and overflowed the runtime (NO ROOM): layout lottery on every such change.
| | bytes |
|---|---|
| block 8968-8B8C, Z80 (master) | 592 |
| the same in byte code (4 native entries CALL zv) | 406 (-186, 31%) |
| interpreter: dispatcher + helpers 86, 38 op handlers 298, 31 call stubs 158 | 542 |
| net | +356 (cb.py 75032 -> 75425) |
Gate POISON=0 59641 (master 59621; TT208/gnum run in the gate's f2 screen, the rest is layout), PASS. Sessions
IDENTICAL on the pilot build (own live masks; PROFCNT shows buy, sell, gnum, the tribble line all ran): mk1 tr1 pm1
eq2 pt3 sv2 eq1 md1.
Verdict: not worth converting the rest. Of 70_cold's 6.9K, ~1.1K is warm (TT111's chart loop 5.6 instr/iter, the
B5d disc-window code 14/iter) and stays native; the cold remainder (~5.2K) at the pilot's rate saves ~1.3K gross,
minus ~45 new call stubs (~225) and the interpreter's 542: ~+500 net at best, for ~5000 hand-written byte-code lines
whose every screen must be re-proved by sessions, a UI ~10x slower in its glue, and the gate cost of the cold screens
the gate does run (TT208, EQSHP...; every block above 0.03 instr/iter). And if the docked screens go to disc
overlays (the plan for the 6128 fit), the bytes saved stop mattering. What would change it: an interpreter core
under ~150 bytes (drop the rare ops for vN1/vN2 and native escapes) and call stubs shared with native callers.
Committed on the main line instead (z80flow dead_insn findings in my files, read and applied by hand, one kind):
SOUS1's exit LD C,255 : LD A,8 (10_platform, 0.43/iter; its callers, 40_logic's sound IRQ loop, reload both),
TL2's LD A,16 before RDKEY (70_cold: the fake VIA read, overwritten), NEWBRK's LD A,(LM_2F55) (72_gM), the SCF
before LB7c_859C (its AND clears the carry), TT170's LD C,255 (70_cold), an INC E before LL5 (A7E1) in 8459's tail.
Not taken: LD A,L in the G_ trampolines (the B6 callee's A, another role's code), B/D zeroings after LDIR (unsound,
see above), and the "H already holds" partial loads (layout-dependent: farcheck --all territory).
| step | cb.py code | gate POISON=0 |
|---|---|---|
| master 1a165b2 | 75032 | 59621 |
| dead instructions (13 bytes) | 75019 | 59619 |
Gate live+POISON PASS; farcheck 0 findings (611 far sites) and --all 0 (1314). All 36 sessions/cov sessions IDENTICAL
on this build (own live masks): cr2 cr3 cs2 dd1 dj1 dm4 dm5 dm7 dn1 eq1 eq2 kc2 kc3 md1 mf1 mk1 mn1 mn2 pb1 pb2 pc1 pl1
pm1 pn1 pn2 pr1 ps1 ps2 pt3 px1 px3 py1 sc1 sv1 sv2 tr1.
## Raster and frame files for size, 11 December 2026 (role raster, round 3, on master 1a165b2)
Files: 20_raster 21_raster2 22_raster3 60_frame 61_frame2 62_frame3.  Method: flight PROF/PROFCNT of the gate per label
and per override (scratch raster_tools/heat.py), the never-run code of the gate AND all 36 replayable sessions/cov
sessions replayed on this build with PROFCNT (dead.py; s36f has no snaps, not replayable), per-session counts at the
changed code (sites.py) to pick the replays.  On master: 36/36 cov sessions IDENTICAL.
The never-run code is small (22_raster3 358 bytes, 60_frame 185, 61_frame2 97, by the union; much of 22's sits in its
table holes, where deleting saves nothing): the 0.9K noted earlier was mostly run by sessions (rzp_sg/rzp_gen/rzf...).
The bytes came from duplicated variants instead: a fast path next to a general one that gives the same result.
| change | cb.py code | NOPs/iter (gate) |
|---|---|---|
| rzf (rzp's register path for k <= 1 boundaries) gone: those rows take rzp_gen / rzp_sg (same r_dpe semantics; 0 in the gate, ~1.5K a session) | -276 | ~0 |
| szq3s / szq3sB (count 3, span unchanged) gone: szq3c does those rows (its end steps find nothing to draw; szm_chb sets L = C) | -452 | -9 (with the above; one R_SETBUF slot less each) |
| f_col's _GZFC once (gzfc), CALLed from f_ship's face loop and LB6_922F (B6 is one segment: plain CALL) | ~-55 | +6 (0.7 faces/iter) |
| f_glyph's 8 unrolled lines (gzgu_8) by gzgu's loop (IXL = 8) | ~-210 | +20 (0.47 glyphs/iter) |
| commit 8306aa3 | 75032 -> 73945 | 59621 -> 59644 |
| the four line loops (rl_line: y major left/right, x major up/down) as two, the direction bytes patched per line (zly: INC/DEC IYL, RRC/RLC D, INC/DEC L; zlx: INC/DEC IX, +-8, the wrap test, the 64-byte wrap as L +- 64 then H + carry + &C0/&3F) | ~-150 | ~+1 (0.03 lines/iter) |
| F_PLANET's planet case (52 bytes): dead by construction (H_CIRC records the planet in line; G_PLANET's only caller is H_SUN, reached in the space view from SUN, which PLANET enters for TYPE 129 only; the chart's suns have QQ11 <> 0) | -52 | 0 |
| r_dla / r_dlb (rzl0 / rzl1) as one loop, r_dla skipping the dirty check by a patched JR; one IXH page slot (szv_ix) | -74 | -3 |
| L_REC's two 3-byte b patch runs by fzl_sb; fzt_padc's 6 NOPs; the disc tail loop's four class copies (gzt) as one with a patched JR (9-byte class bodies); the hangar's f_col (LB6_9249) through gzfc's rows; fzr's two set-up tails shared; two redundant LD L,E | ~-190 | +3 |
| commit d19ea16 | 73945 -> 73481 | 59644 -> 59647 |
| zrow1's edge masks from szm1t (one lookup each); f_wcov's code (no caller in the port) cut to its two operand words, overlapped; JP -> JR where the target is in reach inside a unit (zl, frow, fzr, gzp, gzd, rzp) | ~-53 | ~-1 |
| R_POLY phase B's row loop (zpb, four copies by row AND 3) as one, the colour from zpbt (ALIGN 4) by IYH AND 3 | ~-141 | +18 (2 rows/iter) |
| f_text2's three unrolled 8-line OR chains by fzt_or8; r_segw's boundaries 0..2 by one loop (page in rzsg_pg, IYH counted down), 3 as before; tzdg's even/odd colour set-ups as one (14 + parity, &17F6 + parity) | -143 | +5 |
| this commit | 73481 -> 73144 | 59647 -> 59675 |
Totals: cb.py code 75032 -> 73144 (-1888), data 21860 (same); link.log segs (after fixed-hole packing) 74231 -> 72439
(-1792); gate POISON=0 59621 -> 59675 (+54; ~35 B/NOP), live+POISON pass, farcheck 0 / --all 0 at each commit.
Sessions replayed IDENTICAL (own live masks), per build: dd1 dm4 dn1 cr2 eq2 mn1; dm7 kc3 md1 mf1 pt3 sc1; sc1 pm1 cr2 mn1
md1 sv2; sv2 md1 dn1 kc2 sc1 cs2; cr3 sv2 kc3 dn1 cr2 py1 (chosen by sites.py for each change's code).
Final build (commit 7cd0188): all 36 replayable sessions/cov sessions IDENTICAL.
Priced and left:
- 22_raster3 sz1_f's overlapping-spans block (100 bytes, never run): reachable only when the one-colour row's clip
  (sz_cl / sz_cr) changes a span, which never happens (the frame layer clips the spans to CL..CR first; sz_cl2 and its
  CR twin never run either), but the four exits a fallback would need (tzl / tzl_1 / tzr / none) were not proven
  equal; left.
- szr (350 bytes, r_drg for clean rows) by tzdg (LB5d_8A02): tzdg also widens R_PRWT/R_PRWB, which szr does not;
  not the same side effects, left.
- star unrolls (stqu/stqcp x5, stqo/stqx x5): rolling costs ~7 NOPs a star (20/iter), ~2 B/NOP; the szq A/B copies
  (~3.5 B/NOP), szwx/szkx (1.7), the store runs (<1), zsm2 as a 4-entry table (~3.5).
- R_SETBUF slots at warm sites (LD H,page -> LD HL,(szv_x) : LD L,C): -2 bytes and +3n-4 NOPs a slot (n = uses/iter),
  ~15 slots under n = 1.3: ~30 bytes, not done.
- edge-column glyphs (fzgk_x / fzgl, 79 bytes, never run): columns 0 and 31 are not provably unused; left.
## Flight logic, ship AI, lighting, dials and B4 for size, round 4 (role logicB4, 12 December 2026, on master dfb809c)
Files as round 3 (40_logic 43_logic4 45_hot 50_b4 51_b4dials 52_b4light 53_b4misc 54_b4y 56_dockit 57_gB4a/b/c).
Angle: not peepholes (round 3 took those) but structure: inline copies of one job folded into a shared routine where
the profile prices it at >= 5 B/NOP, duplicate computations of one value given one home, and paths that a global
invariant makes dead.  Priced by flight-only PROF/PROFCNT of each build (scratch logicR4_tools: ann.py, labs.py,
rows.py, and cmpf.py for per-file bytes/NOPs between two builds; covlab.py for label counts in sessions' PROFCNT).
| change | cb.py bytes | NOPs/iter (annotation) |
|---|---|---|
| czv4 (MVEIT's MVS4): the twelve MADs (sign test, same-sign czmac inline, opposite-sign CALL czmadd) as one subroutine czmad (tail-jumps to czmadd); czmadn is the pair's first MAD (its XOR &80 folded in).  +5 NOPs a same-sign MAD (13.7/iter); the opposite sign costs the same as before | ~-386 | +70 |
| czv4's twelve -0 fix-ups for m = 0 (alpha 0.19/iter, beta 0.28) by one loop czm0f over three vectors' two words (HL = the first high byte: alpha &A6, beta &A8) | ~-141 | +17 |
| SCAN's blip position was made three times (bzscan's rare own copy, czspar, czscan_e's).  Now czspar returns Y2 in C instead of storing it, czscan_e and bzscan call it, and czscan_d stores Y2 itself | -140 | +~6 |
| STARS1's QQ11 OR GFORCE test, its GFORCE set-up (mzs_g1), lz_fb and lz_qq: dead by construction.  STARS1 runs only from STARS, reached with QQ11 = 0 (MA66 and its two port copies test it), and GFORCE is non-zero only inside HFS1, which never reaches STARS | -108 | -10 |
| MVT3 (not in the gate; docking computer, MAS1, ~40K calls in kc2): the add and the subtract's low bytes as loops (DE -> K+1, Y kept by PUSH/POP DE), T by BIT 7,(HL) to keep the carry, the sign test by RLA.  (A first version tested S after DEC L: dm5 dm7 kc2 pt3 diverged; the gate never runs MVT3) | -21 | 0 |
| RRL1 (CHPR's glyph, not in the gate): all 8 rows in one loop; W (row 0's low nibble: the 6502 counts Y down) made first | -78 | 0 |
| dzmm9/10/11 (MV40's m-specialised products, 0.4-0.5 calls/iter each) as 2*(x*4)+x, 2*(x*5), 2*(x*5)+x through dzsh / dzsha (+11 NOPs a call) | -80 | +15 |
| TT102's six plain screen keys by CPIR over a 6-byte table, B counting down to the target (DEC B : @J Z: B = 0 there, the carry gmto7s's) | -12 | 0 |
| TA2 (A3DC, the docking computer's entry) loads HL BC DE unshifted and shares TAS2's stores (NORM writes B C D E first) | -23 | 0 |
| ZES1's page clear: 4 x 8 stores a line (0.02 calls/iter) | -42 | +3 |
| DIALS: the changed-span bounds as min/max (two copies), the seven CP 33 clamps by czcl33 | -55 | +2 |
Totals (commits 541a89a, bed5faf and the last): cb.py code 71743 -> 70653 (-1090), data 21792 (same); link.log segs (after
fixed-hole packing) 73131 -> 72041 (six segments now hold code).  Gate POISON=0 59652 -> 59715 (+63; by annotation these
files +85: czmad +70, czm0f +17, dzmm +15, SCAN +6, the STARS1 head -10; the rest is relayout), live+POISON pass,
farcheck 0 / --all 0 at every commit.  Sessions IDENTICAL: dd1 eq2 dn1 (RRL1/TT102 build); pt3 dm7 dm5 kc2 pn2 eq2 dd1
mf1 (bed5faf); all 36 replayable cov sessions on the final build.
Priced and left (under 5 B/NOP, or not mine):
- czv4's per-vector MAD pairs by one routine over IX (~1 B/NOP); NORM's three inline TIS copies as calls (~3); the
  mu16/m8 copies of MVEIT's rotation (~2.2); the planet MVS5 heads as a routine (~1.7); LL48's nine log patches by a
  table-driven loop (~2-3.5: the patch slots are not evenly spaced); f_gkeep/f_gback by an (address, length) table
  (~2); lv_ll's three LLT chains as a loop (~1.6); czscan_e/d and bzscan's three validity heads as one test (~1.7);
  dzmm12/13 composed (2-3.5); MALW's TYPE < 0 tail merged behind a TYPE test (~2.8); czCVnegA into czCVnegB (B holds y).
- (Done on fcbbba8, "stardust tail" below.)  A dead chain for 72_gM's owner: with STARS1's GFORCE exit gone, M
  3B69-3B8B, 3BBC-3BCD and 3BEE-3C5B (72_gM, the compiled PIX1 / kill / respawn tail) are reached only from each
  other; 40_logic keeps LM_39AF's block and LM_3BCD (~70 bytes) only because that chain names them.
- pxpat (45_hot) is not a no-op: nWq and FLIP call it outside record mode, so the STARS passes must re-patch.
- WPLS2's line-list redraw (57_gB4b gbl1/gbl2, 70 bytes) never runs in any session, but CIRCLE fills LSX2/LSY2 in
  the charts, so it is not provably dead.
Merged with master 5c8bee4 (cold R4, raster R4): cb.py code 70158 (master) -> 69068 (-1090), data 21792; gate POISON=0
59417 (master) -> 59494 (+77), live+POISON pass, farcheck 0 / --all 0, all 36 replayable cov sessions IDENTICAL.


## Ships, frame layer and planet files for size, round 4, 12 December 2026 (role shipsB6, fresh eyes, on master dfb809c)
Files: 64_gB6A 65_gB6B5 66_gB6S 67_gB6F 63_data 30_planet 31_planet2 32_planet3 (one label added in 60_frame, below).
Base: cb.py 71743 + 21792, link "segs" (after fixed-hole packing) 70820, gate POISON=0 59652.  Method: flight PROF/PROFCNT
of the base and of each step's build, NOPs/iter by override and by label (scratch shipsR4_w/oheat.py), the FC face data
searched for shared lists (fcdup.py, fcsub.py), zreach and z80flow findings read by hand, and the compact-but-slower forms
of code written for speed where it is cold.
| change | cb.py bytes | NOPs/iter (annotation) |
|---|---|---|
| the pirates' and the hermit's face lists (FC_S24_F, FC_S26_F, FC_S15_F) are the Cobra's, Python's and asteroid's (FC_S11_F, FC_S12_F, FC_S7_F) but for each face's first byte (n + 16 * ramp; not a function of the original's ramp): the three lists go (DROP + LALIAS, 292 bytes), the 40 first bytes are gbf_prt (67_gB6F).  The ramp's only reader is the face loop's gzsh_rd (60_frame: LD A,(HL) : INC HL : INC HL; the one change there is that label); f_ship's set-up (gbf_pir) patches those 3 bytes to CALL gbf_prc for types 24, 26, 15 (gbf_prt[B - 1 + 0/13/26], B = the faces left) and back for the others.  L_REC and f_behind read n and the normals only | -195 | +5 (gbf_pir, 0.11 ships/iter) |
| the Cobra pirate's details (FC_S24_D) are the Cobra's with colour 3 as 8: FC_S11_D serves both, gbf_iv's CP (patched to type - 21 by gbf_pir: 3 for type 24 only; asserted: no other type has a fin or detail colour equal to its type - 21) turns 3 into 8 | -25 | ~0 |
| pf_tilt's y <> 0 components (31_planet2): the three unrolled x/y terms as one subroutine qzb, IXH/IYH (the components' addresses + &A0) stepped down by 2 per call, each call followed by its own tail as before | -164 | +20 (0.47/iter x 3 x ~13) |
| TT20_C (B7c 86EB, 32_planet3): TT54 four times by CALL $+3 : CALL TT54 (the 6502's JSR P%+3 x2), was a 41-byte closed form | -34 | +1.6 (docked charts ~35 ms slower a chart) |
| R_DOT (65_gB6B5): r_dotg's two-pixels-in-one-byte fast path gone, every pixel by r_pclip (same bytes, extents and exits) | -57 | +3.5 |
| zf_s's LD B,0 and LB7_AD29's LD BC,(0x10) (30_planet: no entry reaches them), pm_isqrt's dead E/D exits and its callers' LD C,A (C = A on every exit), F_DIRECT's LD A,0 -> XOR A | -12 | ~-1 |
| zfsh (30_planet, 1.4/iter): the shift by E AND 7 as a DJNZ loop (was a patched JR into 7 unrolled ADD HL,HL : ADC A,A) | -17 | +2 |
Totals: cb.py code 71743 -> 71568 (-175), data 21792 -> 21462 (-330): -505; link "segs" after fixed-hole packing 70820 ->
70576 (-244; the partition differs, g1 alone gave 70525); gate POISON=0 59652 -> 59655, live+POISON pass, farcheck 0
findings in both modes at each commit.  By annotation (flight PROF of base and final, NOPs/iter): 31_planet2 854 -> 874,
32_planet3 1601 -> 1602, 65_gB6B5 24 -> 28, 30_planet 8303 -> 8300, gbf_pir +5: about +28 of the role's 150.
Sessions replayed IDENTICAL (own live masks): g1 build tr1 kc2 kc3 cr2 pt3 dm7 px3 sc1; g3 build sv1 mk1 pm1 eq1 md1 mn1
dd1 cs2; final build all 36 sessions/cov (s36f has no snaps).
Priced and left:
- zfsk (30_planet's zfdiv shift by A, 4.2/iter, 15 shifts/iter) as the same DJNZ loop: -15 bytes for +45 NOPs (built:
  gate 59704); dupseq's count for it was the label's, not the loop's.
- the Python pirate's details (FC_S26_D, 26 bytes): its colour changes (&83 -> &82) are on two of four lines with the
  same colour in the original, not a function of the colour; Asp/others have no twin.  Other FC data: no list is a
  substring or a suffix/prefix overlap of another (fcsub.py), the empty detail lists were already one.
- pf_tilt's y = 0 components (three ~22-byte bodies, 0.59/iter) by the same subroutine or by qzb with the y term
  skipped: ~2 B/NOP.  PC_ROWS' row-side down/up copies as one (rows in C and B, exits zkU/zkE): CALL/RET per row side
  (32/iter) or patching both: ~3-5 B/NOP before the B/C swap.  vzflush's 24 LDI, zfn2's 7 normalisation steps,
  ztmb's 3 crossings, the zf6/zf8 fills: under 2 B/NOP.
- 64-67 cold code (R_DISC2 0.9K, the flare 0.9K, the text map, f_enter, rl_gen): already within ~1.1x of the 6502's
  size; their repeats (span table loads, (IX+d) row walks) are 3-4 byte idioms that a CALL does not shrink.
- z80flow's B/D zeroings at RET (z80flow says dead at today's callers) and the "H already holds" partial loads:
  convention/layout dependent, not taken.
Merged with master fcbbba8 (cold, raster and logicB4 round 4): cb.py 69068+21792 (master) -> 68893+21462 (-505); segs
67771 -> 67634; gate POISON=0 59494 -> 59522, live+POISON pass, farcheck 0 / --all 0; all 36 sessions/cov IDENTICAL.
## Cold code R4: one text code, platform RTX, cross-segment and dead stores, 16-bit pairs (role cold, round 4, 12 December 2026, on master dfb809c)
Files: 70_cold 72_gM 72_gD2text 73_gD2qq 10_platform 11_disc, and 22 bytes in src/rt.asm (gmg6/gmg6a/gmgb).  The
cold UI code was already ~2.3 bytes per 6502 instruction with its peepholes taken (R2, R3): the bytes here came from
structure the earlier passes did not look at: two Huffman codes doing one job, the platform RTX blocks (in segments,
but outside cb.py's count), stores that link.py expands into cross-segment calls or that land in dummy words, byte
pairs that are one word, and a dozen trivial calls.  Measured: cb.py (code + data), the RTX blocks' bytes from the
listing (scratch rtxsz.py: bytes between '; @rtx' and the next marker), link.log segs; gate POISON=0 by cpce on the
gated build.
| change | bytes | gate NOPs/iter |
|---|---|---|
| one Huffman code for TKN1+RUTOK and QQ18 (72_gD2text builds both): one symbol table zhs (45 symbols; was 87 + 46), one count table, one decoder zhsym (ex's zqsym and zqs gone). Every token ends in a symbol of its own (_XEND, a byte no token prints; zhsym's Z = CP _XEND, its carry is read by neither caller). The escape threshold is now the one that makes the symbol table smallest while both streams still fit bank 1's hole (3583 of 3584) and row 31 its 64 bytes; QQ18's per-symbol decode cost is unchanged (~88 NOPs, scratch thr.py) | cb -151 | (gate -35 with the sound fix) |
| DETOK's and ex's group sum + token skip as one subroutine zxsk (both use groups of 4); TT47 (no caller left) dropped | cb -32 | ~0 |
| sound (zsn, 0.43 calls/iter): N = D<<4 \| low computed once (a 27-byte SLA/SRL block whose result the next lines overwrote), a dead 12-byte block on the noise-volume path, RRCA x5 as RLCA x3 (twice), the three AY register tails one CALL zay | RTX -56 | faster |
| disc RTX: zfind returns Z with HL and C (no HL = 0 tests), one dispatch on the command after it, the free-entry walk and zcat by znext, zslotts takes the slot in A (zslot gone) and leaves ztrk to zseek, zdos's second ztrk store, zmoton/zmotoff share zmot, zrd/zwr end in JR Z,zfres (zfres moved between them) | RTX -54 | 0 |
| k_setbuf7 (M 25A7): 57_gB4c's k_pre reads the seven k_pd operands as two words (asserted), so two stores; link.py had made each of the seven a 6-byte call of the zw0_3 cross-segment write thunk | cb -36 (+~15 zw) | 0 |
| rep (B5d 8D06): five of its ten operand stores went to 20_raster's dummy words (r_ftail's 8E05..8E21, frow's 8D79), two to krow's own slots; krow now reads frow's operand words (LD HL,(OB5d_8D58) / (OB5d_8D6C)) | cb -21 | ~0 |
| the ten G_ trampolines (M 2698-27BB) as CALL gmg6 : @J fn: gmg6 (rt.asm) maps &F4 = 6 keeping A and the flags (gmg6a: A = 6, as the 6502 passes it) and leaves gmgb, gback's copy, as fn's return address (gmto7x's trick); G_HLL9 (27D0) left as it was | cb -67, rt +22 | ~+1.5 |
| STARS2/STARS6 (0 in the gate): IX / IY = SX+Y once per star, the star's table bytes (SX SXL SY SYL SZ at +0 +21 +42 +63 +84) as (IX+d); ANGRY's (INF) bytes by IX | cb -41 | 0 |
| byte pairs as words: copies and constant stores to adjacent addresses by LD HL,(nn) / LD (nn),HL (jmp, TT112's copy, cz14t, the TT15 set-ups of TT14/TT105/TT23, HFS1, TT11, H_EE31, FRS1, STARS2's RAT/RAT2, SOS1, MULTS, MULT12, HITCH, TAS1, TAS4, TACTICS/DOCKIT's RAT/RAT2, HALL's XX0 and Q/R, TT111, TT111's E1/E2, cz111f, gmhcr, MAS1 by ADD HL,HL, cz15g, BLINE's 087E/097E rows by INC H); one-bit read-modify-writes as SET/RES/BIT (HL) (TN1, TA3, H_EE31) | cb ~-120 | ~-2 |
| trivial calls: SCALEY (SRL A) and SCALEX (RET) by @C, now in line / dropped; DOXC/DOYC (a store and RET) in line at their six callers; BOMBOFF's table head from the loop; TACTICS's two INWK OR tests one subroutine (gmtz); HITCH's two CCF : RET tails one; HLOIN2's RET (no caller) | cb ~-50 | ~0 |
| TT35's K:S doubling, two of its three runs, one subroutine gmk2x | cb -11 | ~+2 |
| commit (this build) | cb.py code 71743 -> 71269 (-474), data 21792 (same); RTX 1193 -> 1083 (-110); segs after packing 70820 -> 70182 (layout: +-300) | POISON=0 59652 -> 59618 |
Sessions IDENTICAL (own live masks): dd1 dj1 dn1 dm4 kc2 mf1 eq2 cr2 md1 sv2 tr1 pt3 on the build before the
trampoline / k_setbuf7 / rep / zxsk / gmk2x steps (MDISC sessions: the disc RTX; text, sound, stars, tactics), and
pt3 md1 mf1 cr2 on this build.
Second step (same role, on 094bbda):
| change | bytes | gate NOPs/iter |
|---|---|---|
| zhs (the 45 symbols) to row 31 of block 7 with zhcnt (any segment reads it, as zhcnt), ex's group lengths zqx (36) from there to ex's segment; the escape threshold's fit test is now counts + symbols <= 64 | cb -9 | 0 |
| TT26's word wrap DAL4 (BUF shift down by LL+1) by LDIR (Y and X dead after: DA5/DA6 reload them); TT37/T_GAME's patch pair, PH22's INWK+27/28 and TITLE's LD L/LD H pair as words; EQSHP's X+1; STATUS's four flag-picked czp2 calls as CALL NZ (czp2 binds to STATUS), crep's rep call as CALL NC; six more inline XC/COL set-ups (zixc/zicol: DOXC's new in-line sites, BOMBOFF, HME2) | cb ~-30 | ~0 |
| z80flow findings on these files, read and applied by hand, one kind per pass: dead E/C/A loads (HALL's LD E,255, MULTS's LD C,A, JAMESON's LD A,C), B = 0 / B = &F6 / B = &FB already held (LD C,n for LD BC,n: zfill, zkline, zay x2, zseek, zrd, zwr, JAMESON, LOD), zfres's BC (both entries hold &FB7E), zsn's LD D,0 (D = 0 by the callers' convention), cpf's LD A,0 : RET as XOR A (flags dead), H_CHAR's LD L,LOW (H asserted equal), SOUS1's CALL zsn : RTS as JP zsn (SOUR1's RTS not emitted), zslotts's JP zseek and gclr's JP NZ as JR. Not taken: the FDC's INC C (ports differ in the low byte), B/D zeroings after LDIR, and H/L-already-holds loads whose value comes from another piece (layout) | cb ~-15, RTX ~-15 | ~-2 |
| H or HL already set by the same block (no call, no other entry): LD L,LOW(...) for LD HL,... with the high bytes asserted equal (T_FLARE's and T_KFRAME's KMODE tests x3, H_EE31's XX15+4, TT154's QQ29 index, krow's k_hi) | cb -6 | 0 |
| this commit | cb.py code 71269 -> 71223, data 21792 (same); RTX 1083 -> 1070; segs after packing 70182 -> 69873 | 59618 -> 59625 (layout) |
Totals for the round (master dfb809c -> this commit): cb.py code 71743 -> 71223 (-520), data 21792 (same); RTX blocks
1193 -> 1070 (-123); the k_setbuf7 zw expansions (5 x 3) and the zw0_3 thunk on top; listing bytes of these files
(thunks excluded, scratch files.py) -604; runtime +22 (gmg6/gmgb; 94 bytes free in this layout); bank 1's hole
3415 -> 3583 of 3584, row 31 of block 7 61 -> 59 of 64; segs after packing 70820 -> 69873 (layout-dependent: the
fixed-hole packing moved 1314 bytes here, 913 on master). Gate POISON=0 59652 -> 59625 (-27), live+POISON pass;
farcheck 0 and --all 0 at both commits.
Sessions: all 36 replayable sessions/cov sessions IDENTICAL on this build (own live masks): cr2 cr3 cs2 dd1 dj1 dm4 dm5
dm7 dn1 eq1 eq2 kc2 kc3 md1 mf1 mk1 mn1 mn2 pb1 pb2 pc1 pl1 pm1 pn1 pn2 pr1 ps1 ps2 pt3 px1 px3 py1 sc1 sv1 sv2 tr1.
Priced and left:
- DETOK's groups of 8 tokens (zhx 70 -> 35 bytes, ~16 bytes of the hole back): ~+13 NOPs/iter (DETOK skips 2 more
  tokens a call, 0.0054 calls/iter), ~3 B/NOP: not taken.
- zfill's 16-byte logger clear by PUSH (SP in zero page under DI, SPOK): -13 bytes for +3 NOPs/iter: not taken.
- G_CHAR/G_DELCHAR/G_CLRTEXT's shared &F4 save head (a runtime helper like gmg6): -7 for ~+3 NOPs (0.32 calls/iter).
- NOISE's two table groups by IX/IY (-7): every caller would have to tolerate IX/IY changing; not checked.
- an inline-token helper for the 16 LD A,n : @C DETOK sites: needs an F_ thunk in the runtime, nets ~+3.
- the remaining cold UI code (70_cold, 72_gM) is at ~2.2-2.5 bytes per 6502 instruction; DOENTRY (3.1) keeps BIT
  tests for BAY's carry, HME2 (3.1) and the MA tails (2.8-3.0) are tests between calls.
## Raster and frame files for size, round 4, 12 December 2026 (role raster R4, on master dfb809c, merged 63c3b31)
Files: 20_raster 21_raster2 22_raster3 60_frame 61_frame2 62_frame3.  Method as round 3 (flight PROF/PROFCNT per label,
the never-run union of the gate and the 35 replayable cov sessions); the new angle was "defensive" code that the
frame layer makes impossible, and runs/tails that one copy can serve.  Edits to generated text are post-passes on the
final override text (asserted counts), at the end of 22_raster3.py.
| change | cb.py code | NOPs/iter |
|---|---|---|
| no clip in the disc rows: every R_NDISCL/R span is inside CL..CR or empty (fzfast only inside the window; fzslow's thresholds give L = CL, R = CR; the fills write 255/0; kept rows have the same window in fdk_chk's key; F_FRAME sets 2..253).  sz1_d's clamps never ran in the gate or any session.  Gone: sz1_d / rz2 / szr / tzdg clamps and their CL/CR patching, sz1_c and tzr's clip tests (szm_lp jumps to sz1_cf / tzrf), the RWS_FAST switch (and fzfast/fzslow's &18FF stores), and sz1's overlapping-spans strips (only a changed clip could make an overlap reach sz1_d: now JR sz1_ap) | ~-330 | ~-220 |
| szwx_r / szkx_r: CALL szw_r / szk_r then the row exit, in place of their own 128-byte runs and edges | -307 | ~+30 (3.3 strips of each/iter, +8 each) |
| rzs (the disc span core) patches szw_j and jumps to szw_lw: the same jump-in run (offset 128-2k, end 126 on) and right edge | -139 | ~+10 |
| f_glyph's edge columns through gzgu's loop with a font-byte mask (fzgm_m: AND &3F for column 0 = screen AND &33, AND &FC for column 31 = AND &CC) in place of OR A; fzgl's masked copy gone | -65 | ~+4 |
| f_hwbuild without the 6502's leftovers (&D2, &E0, Y, A: its two callers reload A and always rebuild the rows after it; F_FRAME restores &D2-&E1) | -56 | -1 |
| tzl_1's colour / black strips end in tzr's (tzr_cm / tzr_bm); tzb_lb2 = tzb_lb; one T_SPAN call for the sight's two spans (fzsg_spn); f_discs' three T_DISCROWS exits as one; tzrf's exits through tz_d1 | ~-115 | ~+5 |
| R_SETBUF slots read from szv_* at sites run under ~1.1/iter (rzx6/7/8/12/13/30/31/37/48/51/56/58, rzm_ixh, tzbs0/1) | -24 | ~-5 |
| dummy operand words (_dum) nothing references (incl. rep's, gone with 63c3b31) dropped; szg's, szr's, rzp's, zrow1's, szck and szv_dl/dr/ix variables into the szpt / szyp table holes (sz1_left's old room) | ~-75 | 0 |
Totals on dfb809c: cb.py code 71743 -> 70682 (-1061), data 21792 (same); gate POISON=0 59652 -> 59457 (-195);
live+POISON pass; farcheck 0 / --all 0.  Merged with 63c3b31 (rep's dummy-word stores gone, so its five dummies
dropped too): cb.py code 70158, gate POISON=0 59417 (master 59625), live+POISON pass, farcheck 0 / --all 0, all 36
replayable cov sessions IDENTICAL (s36f has no snaps).
Priced and left:
- szr by tzdg (rzp's rzp_rq path), tried: -359 bytes for +463 NOPs (szr is 1.18/iter and tzdg's dirty-extent set-up
  is far slower); tzdg taking clean rows the other way saves nothing.
- szq's A copies' cold nodes (~400 bytes, <10 NOPs): A sets WL (H') at its first strip and B never does, so handing
  A's node k to B needs WL found ahead (the node conditions again); no cheap form found.
- szk's run as szw's (A = colour run, one tail): ~3.4 B/NOP; zpb_s by zspan: zspan's unit is fixed only by layout
  and its L (row) cannot cross an @C; the gzs class copies, the fzfs fast loops and fzl_dot's three axes as loops:
  1.2-2 B/NOP; fzsl_all, f_disc2's second-planet case, the edge columns: plausible, kept.
- R_SETBUF slots at n ~1.1-1.2 (rzx35/36/52): -1 byte each for ~+0.5 NOP.
- R_SETBUF's list keeps only labels defined when it is built (22_raster3 "R_SETBUF again"): a slot variable moved
  into a hole filled after that point loses its updates (found the hard way: gate SCREEN diff at iter 63).

## Stardust tail removed (12 December 2026, on master fcbbba8)
With STARS1's GFORCE exit gone (logicB4 round 4), the hand-written copy of the 6502's slow stardust tail (72_gM M
3B69-3B8B, 3BBC-3BCD, 3BEE-3C5B: stld/stpa/stps/stle, STC1/stlm, KILL1), 40_logic's M 3BCD-3BEE (stle1) and the
loop-back block LM_39AF in front of lz_body (only gmstmn's JP named it) are deleted; M 3B69-3C6D is now one empty
override in 40_logic (with mlbz..stlb and mlqr, empty before), and x6z's JSLOT drops the stle/stlm slots (3BCB, 3BEE).
Proof of deadness on fcbbba8's build: (1) no label of the chain (LM_39AF LM_3B69 LM_3B81 LM_3B86 LM_3BBC LM_3BC5
LM_3BCB LM_3BCD LM_3BEE LM_3C3B, gmstm1-4/gmstmo/gmstmn/gmstlm9, zstk0/1, zj35-38) is named in elite.asm outside the
chain, nor in src/rt.asm or any tools/*.py; (2) no 16-bit word in elite.lst equal to an address in the chain
(seg1 C40D-C429, CA0D-CB0E) other than other segments' own labels at the same paged addresses and math-table bytes;
(3) in the BBC listing the only absolute references into 3B69-3C5B are STARS1's STA stle / STA stlm (3943/3946, in
the native 392C-3B69) and the chain's own JMP STL1; (4) zreach lists LM_3B69 / LM_3BBC as unreachable runs; (5)
PROFCNT: 0 M1 fetches in the chain (config 1, where lz_body runs 198,800 times) in the gate and in all 36 replayable
cov sessions (lz_body 41K-239K each, 0 in pb2 / pn1).
cb.py code 69068 -> 68783 (-285), data 21792; gate POISON=0 59494 -> 59497 (+3, relayout), live+POISON pass,
farcheck 0 / --all 0, all 36 replayable cov sessions IDENTICAL.
Merged with master 7a6d593 (shipsB6 R4): cb.py code 68893 (master) -> 68608 (-285), data 21462; gate POISON=0 59522
(master) -> 59530 (+8, relayout), live+POISON pass, farcheck 0 / --all 0.

## Ships, frame layer and planet files for size, round 5, 12 December 2026 (role shipsB6, fresh eyes, on master 19101db)
Files: 64_gB6A 65_gB6B5 66_gB6S 67_gB6F 63_data 30_planet 31_planet2 32_planet3.  Base: cb.py 68608 + 21462, link
"segs" after fixed-hole packing 67074, gate POISON=0 59530.  Method: flight PROF/PROFCNT of the base (NOPs/iter by
override and by label), PROFCNT and RPROF of the cov replays and the gate on the base build (never-executed code,
unread bytes), z80flow findings and zreach read by hand, every data label of the maps checked for references (label,
label+offset, a neighbour's word access) and reads, and the hot planet code read for copies that a fall-through or a
reordering removes at no cost.  (Bytes per row counted from the edits; the totals below are measured.)
| change | bytes | NOPs/iter |
|---|---|---|
| PC_ROWS' record set-up (30_planet): the zxm0/1/4/5, zbdv/zbuv patches and the zolu/zold/zK reset done once before the near/far split (zrf1, the far records' path, had its own copy); zrfs moved next to its two JRs | -42 | 0 |
| the row fill (zf6, 15 pairs entered part way, then zf8's 16-pair DJNZ loop) as one 16-pair block: enter at 16 - (n AND 15) pairs, B = n/16 + 1 passes | -33 | +2.5 |
| ztr / ztslow: their identical "rows move down or up" set-ups (row step patched into the copy loops) folded into ztkeys, which both call; L/E/B from (0x1133) as one word | -55 | ~0 |
| ztr's window and radius checks (0x0A..0x0D, LB6_80BF against zck2/3/6): the cache's hit path makes them first, before the moved-records test, so ztr starts at the centre check | -32 | ~-1 |
| zrow_r_d/u fell through a copy of the row body into zput's identical copy: the copy goes (zrow_r falls into zput) | -66 | 0 |
| zrb1 shares zrow_bs's flip-and-put tail (JR) | -16 | +1 |
| pm_fdiv's 24-bit inputs (zfbig) and zfdivr's high operand (zfrb): INC L / INC E into the normal path's loads (both cold) | -27 | 0 |
| pzv_a32 (8 bytes) and pzv_zs's unused 21 bytes (DS in the maths override); pz_fdiv16's CALL (no caller) | -32 | 0 |
| z80flow, each read by hand: pc_abdfq's LD B,0 (all four callers reload B), zr6's LD B,0, zold's LD D,A, qzhold's LD D,0 (PF_HOOK pops DE), pm_isqrt's LD A,C x2 / LD E,0 (its callers read C), zvnb1's ADD A,A (A = 0 there), rwss_ok's XOR A (A = 0), zts2's LD A,0 -> XOR A | -17 | -9 |
| JP -> JR now in range in the row sides (x2 sides), zf9, zrec, ztr's four JP C,ztslow | -14 | ~-1 |
| F_CHAR's two XC-1/YC/K3 loads as gbf_xy; f_delchar0's removal tail jumps to f_char1's identical gbf_c2 | -17 | 0 (cold) |
| rl_b (LB5_B0E1): stored by rl_gen and rl_line, read by nothing (no reference, no read in the gate or the sessions): the stores and the byte | -12 code, -1 data | 0 |
| unread data (no reference with offsets, no read in the gate or any session): the planet's B7 workspace B522, pv_cn/pv_rc B535-B538, B547, B566, pc_tb B56E, B570-B571, B57B-B580, pcv B5A7-B5AC; k_tab (B7 B800, 6); B6 f_ysav2, fc_lo/hi, fmk_kb, f_cy/f_r, F_PLZH/L; A r7_yminH | -40 data | 0 |
Not dropped: pv_r (B52F: unused, but pc_circ reads LB7_B523+14/+16 across it; x6z keeps label+offset references at
their BBC distance, so a dropped byte inside such a span moves the target: this cost one failing gate, screen wrong at
iter 62; every dropped byte is now checked against all label+offset references, scratch cross.py); f_behind's copies
fb_x..f_bdx and f_gy (B6 9795-979C, 95AB: no reference, but they lie in the 256 bytes from LHZ_D781-1 (RUPLA) that
PDESC's scan reads: 70_cold's czpd1, NRU% = 0, so Y runs 0, 255 .. 1 as on the BBC; found with a cpce RWATCH, scratch
shipsR5_cpce).  That scan compares bytes of THIS layout (fixed data after RUPLA/RUGAL) with ZZ where the BBC compares
its own memory after RUPLA: a byte equal to the system number there whose RUGAL partner passes would show a mission
description on one machine and not the other (latent; no session hit it).
Totals: cb.py code 68608 -> 68259 (-349), data 21462 -> 21421 (-41): -390; link "segs" after fixed-hole packing 67074
-> 66923 (-151; g3, before the data drops, gave 66888); gate POISON=0 59530 -> 59514 (-16), live+POISON pass,
farcheck 0 findings (575 far sites) / --all 0 (1261); all 35 replayable sessions/cov IDENTICAL (s36f has no snaps).  By
annotation (flight PROF, NOPs/iter): 30_planet 8300.0 -> 8288.8, 31_planet2 873.7 -> 870.8, 64_gB6A 122.6 -> 122.1,
67_gB6F 1080.1 -> 1079.0: about -16, none of the role's 150 spent.
Never executed in the gate or any cov session (PROFCNT, base build), in these files: f_unstar's body (gbf_u1, 76),
F_DSTAR (50), f_behind's hit path (gbf_b2, 38), pms_core's and pm_fdiv's wide-operand paths (zcb1/2, zcr1/2, zfrb,
zfb's shifts), zsat: all reachable by construction (pv up to 6144, a ship behind the planet, stardust in the docked
views), so kept.
Priced and left: the PC_ROWS cache keys as a ztkeys call from zcmiss (-17 B, ~+7 NOPs); zrow_l's body copy as a JR to
zput's (-33 B per side, +3 NOPs x ~10 rows/iter); vzm1/vzm's two R_F/PC_ST/R_M1 tails as one (-19 B, ~+6 NOPs);
zins as a jump into zput's body (-9 B a side, +4 NOPs x 2/iter); f_lasers' four lines as a loop (-6 B: its table would
be code-segment data named by one routine); F_LINE/F_CLOUD/F_SHPPT's record stores as one subroutine (net ~0).
The fb_x..f_gy drop on top of this (-9 data; the PDESC scan reads this layout's bytes there either way) was linked and
gated (59514, pass): segs 66937, +14 against without it (the partition moved), so it was left out.
## Raster and frame files for size, round 5, 12 December 2026 (role raster R5, on master 19101db)
Files: 20_raster 21_raster2 22_raster3 60_frame 61_frame2 62_frame3.  Angle: producer/consumer invariants between
the frame layer (and PC_ROWS) and the raster, each proved from the BBC source and checked by PROFCNT over the gate
and the 36 replayable cov sessions on 19101db's build (the removed tests never took / the removed code never ran).
Two invariants:
- (W) the clip window is a constant wherever f_discspans and R_POLY run: F_FRAME sets R_CL, R_CR, R_CT, R_CB = 2, 253,
  1, 191, and before f_dots nothing writes them (the only writers in the BBC source are F_FRAME, R_INIT and F_PDOT,
  which f_dots calls; T_GAME puts R_CT, FMLTU's P, back; LL42P leaves &06-&0F alone).  f_discspans runs only in
  f_discs / f_disc2, T_POLY's callers (f_ship, f_item's fins and details, the hangar's fh_rect) only in f_ships /
  ff_lin.  Checked: fdk_chk's window compares never failed (gate 967 / sessions 324-5615 keys each, all equal).
- (B) disc boundaries are inside their span and sorted: PC_ROWS (30_planet) inserts a crossing x only for
  L < x <= R (x <= L flips the colour, x > R is dropped; zrb's pair likewise) in order, so a row's new list is
  L < N1 <= .. <= Nc <= R, and the old list (a previous frame's new list, kept with its span and count) the same.
  szg's lists for a changed count stay non-decreasing (padded with R + 1, or shifted down onto L).
| change | cb.py code | NOPs/iter |
|---|---|---|
| (W) fdk_chk's key without the window (four compares; gzdc_end's two stores; fdk_k 7 -> 3 bytes) | -44 | ~-38 |
| (W) f_discspans: gz_crcl gone (the clipped loops' CL / CR slots assembled as 2 / 253), the clip tests and fzclamp set-ups as immediates | -68 | ~-6 |
| (W) R_POLY phase A: B = CL, C = CR + 1 - CL, r_cr1, the 1..191 row clamp and fzq's CL as immediates | -17 | ~-10 |
| (B) szq's A copies: f<j> (old boundary left of the previous new one) never takes in A: node j-1 drew nothing, so O(j-1) >= N(j-1), and O(j) >= O(j-1); 9 tests and blocks gone | -45 | ~-3 |
| szq's A copies share their cold strips (node j >= 2: 12 strips) with B: WL store (LD H,A / LD H,N<j>; c = 3: LD (szwl3),A, EX AF,AF' round LD A,N<j>) then JP into B's identical body (checked instruction for instruction at link time) | -187 | ~+2 (0.5 strips/iter) |
| (B) tz1s / tz2s: the old boundary's clamps to L / R + 1 and tz1s's "nothing to draw" tests (span unchanged: never), tz2_k1 / k2 | -49 | ~-15 |
| (B) tzoe: both strips always there (tzoe_f / tzoe_n and their tests gone); szr's loop: no x <= L or x > R case | -36 | ~-5 |
Totals: cb.py code 68608 -> 68126 (-482), data 21462 (same); link.log segs after packing 67074 -> 66679 (-395);
gate POISON=0 59530 -> 59340 (-190), live+POISON pass, farcheck 0 / --all 0.
Commit 68bace7; all 36 replayable cov sessions IDENTICAL on its build.
| change | cb.py code | NOPs/iter |
|---|---|---|
| (W) the stars (21_raster2 stw): no per-frame window compare and no stw_new (the clip operands remade on a window change): CL 2, CR - CL 251, CT 1, CB + 1 - CT 191, CB 191, stw_wh 1 assembled in.  T_STARPLOT runs at F_FRAME's end, after f_dots, where R_CT is F_PDOT's GPCT (T_GAME's copy of R_CT, 1 in the frame); checked on a build that wrote row 31 (cpce stops) on any other window at the star set-up and in the text overlay: gate and all 36 sessions clean | -117 | ~-30 |
| (B) tzoe: count 1 means L < b <= R, so no empty-span / R = 0 tests | -6 | ~-1 |
| szq3c's A w1 strip shared with B as well (0.5/iter, +3 NOPs each: ~8 B/NOP; the other j = 1 strips are ~4 B/NOP, left) | -12 | ~+2 |
| (W) the text overlay (f_text1's fzt13, f_glyph's fast-path test and fzgk_y's clip) with CT = 1, CB = 191: a row r
(0..23) is wholly inside unless r = 0 (same trap build) | -16 | ~-3 |
Totals for the round: cb.py code 68608 -> 67975 (-633), data 21462; segs 67074 -> 66389 (-685); gate POISON=0
59530 -> 59304 (-226), live+POISON pass, farcheck 0 / --all 0; all 36 replayable cov sessions IDENTICAL on the
final build (s36f has no snaps).
Merged with master 0d513f6 (shipsB6 R5): cb.py code 68259 (master) -> 67626 (-633), data 21421; segs 66923 (master)
-> 66313 (-610); gate POISON=0 59514 (master) -> 59294 (-220), live+POISON pass, farcheck 0 / --all 0; all 36
replayable cov sessions IDENTICAL on the merged build.
Not kept: szq's k0 / k<c> equality tests looked dead by (B) (N1 > N0, N(c+1) > Nc) but szg's padding and shift
make both equalities real.  The j = 1 strips' sharing (~80 bytes, ~7 strips/iter at +3 NOPs: 3.8 B/NOP).
Left for other roles: 30_planet's PC_ROWS cache key (zck2 / zck3) compares the window too, and PC_ROWS runs in
f_discs under (W): those compares never fail either (shipsB6's file).

## Flight logic, ship AI, lighting, dials and B4 for size, round 5 (role logicB4, fresh eyes, 12 December 2026, on master 19101db)
Files as rounds 3/4.  Angle: leftovers.  Much of these files was written when the gate compared every byte, so they
make the 6502's temporaries (P Q R S T T1 K, SC, RAT2 ...) exactly where a reader might see them; under live masks most
are dead.  Evidence for each store dropped: (1) every cov session's live masks (bbc.snaps + live.dead; scratch
logicR5_tools/qlive.py) have P Q R S T T1 K COL X1 Y1 Y2 SC dead at every snapshot, QQ11 <> 0 included; (2) cpce's
dead-store census (DSTORE) on the gate and on cov session replays (scratch dsrun.sh: PROFCNT + DSTORE per session on the
base build; dsj.py / dsread.py join the censuses by (file, label, k-th instruction) and list each writer's recorded
readers): a store goes only when no reader is recorded anywhere and the code after it was read to see why.  The census
covers flight iterations only, so docked callers were checked by hand (BOX's second LOIN reads X1, so LOIN's swapped
X1 stays; COL, read by PIXEL outside record mode, stays wherever a non-record caller exists).
| change | cb.py bytes (~, by step) | NOPs/iter (annotation, ~) |
|---|---|---|
| czv4 (MVS4 x3) and MVEIT's MVS5 pairs: no QQ11 <> 0 leftovers (czv4l's Q R S T T1 P, the last pair's out-of-line call through bzm5c); the inline MVS5's T (ADD's fallback sign) and LM_3E62's K and (S R) / T not stored; RAT2 (146) stored only for the out-of-line pitch group (LM_3E62 reads it; TACTICS and HAL5 set it before their reads) | -235 | -140 |
| LOIN: UP and DOWN as one loop (the row step dzLst, its H delta &F8 / 8 patched per line; the exit tests it); the row step itself 16 bytes, not 21 (bit 6 of H after the step says "wrapped"; the L borrow / carry folds into one SBC / ADC); the SWAP exchange shared (dzLswp); the pixel mask made in dzLxy; SC, S and R not left at the exit (dzLsc gone; Y = E still made: BOX's tail call hands it on) | -137 | -5 |
| SPS2 (compass): the quotient is \|A\| / 10, a function of \|A\| >> 1: 64-entry table, not 128; Y by LD E,0 : RET Z | -69 | -2 |
| GFORCE tests in pxpat and PIXEL: GFORCE is non-zero only inside HFS1, which draws circles (no stardust pass, no PIXEL) | -15 | -3 |
| MA15's FAROF / MA27 head (43_logic4 M:3292, nz15m/nz15t) jump into MALW's copy (40_logic _mwtail: zmw_far, zmw_t) by plain JP | -35 | ~+1 |
| face loop (LL9): XX12+2..5 not made at the exit (XX12 / XX12+1 are read: 72_gM gmbl1); bzf94's Q R S (bzf89 rewrites them) and bzf89's P R S T; MV40's m = 0 K; DVID3B2's first K+3; LL61's S; PROJ's negated K | -70 | -4 |
| maths leftovers: FMLTU's P = X, MULT1's T1 = q-1, DV's T, SQUA's T, PX22's T x2, LL5's S = T = 0, DVIDT's (P+1 P) / \|Q\| / T, CHKON's P+1, DOT's X1 and Y1-1, BUMP2/REDU2's T | -53 | -12 |
| dials: DIL's SCH += 2 (every bar sets SC first) and &CB2 (never read: bzqdseg takes the line count from &CB1); SCAN's &CB4 and &CCC, DOT's &CAC (never read) | -31 | -3 |
Totals: cb.py code 68608 -> 67957 (-651), data 21462 (same); gate POISON=0
59530 -> 59346 (-184), live+POISON pass, farcheck 0 / --all 0.  Sessions IDENTICAL: pn2 dm5 py1 kc2 mf1 cr2 (after the
MVS5/czv4 step); mf1 md1 tr1 kc2 dm5 pt3 with POISON=1 on this commit's build.
Second step: LL17 takes log 197 as a build-time constant (LD IX,nn; was the table lookup) and leaves no Q / R; LL10 does
not mark XX3 (the gun vertex's &FF, &FF at &100 + C, never read) nor store T; the vertex loop does not store CNT; the
explosion cloud does not set COL per particle (drawn in record mode only: PIXEL's H_DOT hook takes the dot to the frame
layer, COL unread; 33,110 stores in the sessions' census, none read).  cb.py code 67957 -> 67910 (-47); gate POISON=0
59340, live+POISON pass, farcheck 0 / --all 0; pn1 pb2 kc2 dd1 cr2 eq1 IDENTICAL with POISON=1.
Third step: SCAN's rare own path leaves no X1/Y1; LL51's exit no R/S; f_gkeep/f_gback no longer keep Q (its restore is
never read); MVT1's SFS2 entry no S/T; the autopilot's ASL INWK+29/+30 are not written back (INWK is the docking
computer's scratch copy, reloaded by MAL1 first).  cb.py code 67910 -> 67869 (-41); gate POISON=0 59336, live+POISON
pass, farcheck 0 / --all 0; dm7 dm5 py1 kc2 mf1 sv2 IDENTICAL with POISON=1, and 26 more cov sessions IDENTICAL on
this build (the full 36 on the merge with master, below).
Round 5 totals (three commits, against master 19101db): cb.py code 68608 -> 67869 (-739), data 21462 (same); link.log
segs after fixed-hole packing 67074 -> 66302 (-772); gate POISON=0 59530 -> 59336 (-194); these files by annotation -211 NOPs/iter
(52_b4light -137: czv4's QQ11 test and IY saves, MVS5's QQ11 tests and T stores, RAT2), so the role's budget is
untouched.  Checked and left: COL stores (MSBAR and non-record PIXEL / LOIN read it: LL9's head for the hangar, SIGHT's
fallback); LOIN's swapped X1 (BOX's second call reads it); ZES's SCH (its slow path reads it); the census also lists
dead stores in cold code that resets state (WPLS2's LSP / LSX2, TT66's LSP) which a docked chart may read, so they stay;
the never-run code left in these files (union of the gate and 26 sessions' PROFCNT) is rare paths of 10-45 bytes each
(CHPR's scroll, WPLS2's redraw, CIRCLE's H_CIRC drop path, KILLSHP's sun branch).
Tools (scratch logicR5_tools): qlive.py (snapshot liveness of temporaries per session), dsrun.sh (cov replays with
PROFCNT + DSTORE), dsj.py / dsread.py / dsall2.sh (census join and recorded readers), dsrd.py, never.py, dbl.py.
Merged with master a619f8e (shipsB6 R5, raster R5): cb.py code 67626 (master) -> 66887 (-739), data 21421; segs after
fixed-hole packing 65621 on the merged build; gate POISON=0 59294 (master) -> 59088 (-206), live+POISON pass, farcheck
0 / --all 0; all 36 replayable cov sessions IDENTICAL on the merged build.

## Cold code R5: dead BBC hardware state (&F4, VNT3), screen heads, PDESC's NRU% scan (role cold, round 5, 12 December 2026, on master 19101db, merged dae3dd3)
Files: 70_cold 72_gM, and src/rt.asm's cold helpers (zto4, gmg6, gmgb).  Angle: cross-routine invariants rather than
routine-by-routine peepholes.  zreach on 19101db's build lists nothing unreachable in these files but 10_platform's
binding JP (LB4_BAD5: JP zfill, kept); a scan for callees whose every caller loads the same constant found one pair
(TT219's LD A,(QQ29) : LD (QQ29') before 914D, 6 bytes, not taken yet).
| change | cb.py code | gate NOPs/iter |
|---|---|---|
| &F4 (the BBC's ROM-bank copy) is dead on the CPC: it is in no snapshot region (ref/gate/regions.json: ZP is &00-&E3), the interrupt and runtime never read it, and its only readers were the save/restore pairs TTX66M (1F36) and G_CHAR/G_DELCHAR/G_CLRTEXT, whose exit A (the saved &F4) no caller reads (H_CHAR/H_DEL reload A and set the flags; RR4 after cls/45_hot's TTX66M call does LD A,(20) : OR A).  Gone: every &F4 store in 72_gM (T_DOT, T_GAME, T_FLARE, tk_line, T_KFRAME, T_KOFF/KCOMMIT/KROWS, gback, the G_ trampolines' LM_26F1/G_HANGAR, NEWBRK; A loads kept wherever A may be read), the three G_ save/restore heads (H_CHAR/H_DEL/H_PTCLS call F_CHAR/F_DELCHAR/F_CLRTEXT by @C), TTX66M (LALIAS LB4_8C49), gmg6's and gmgb's stores and zto4's (a bare RET kept for 57_gB4*'s call sites), the two CALL zto4 in ISDK/MAC1 and gmto7x in front of DOENTRY; the RES2 (1F80), 8F0D (2088) and FRCE (21AB) stubs by LALIAS (their targets drop no return address); SVE's (1F5C) keeps its frame (NEWBRK's @JX returns through it) | -147 | -11 |
| DOVDU19 (M 2B0D: STA VNT3+1, the dashboard palette the original IRQ set): nothing reads VNT3 on the CPC (and the Master IRQ no longer does) and it is in no snapshot: its five LD A,n : @C calls in 70_cold and its body gone | -29 | 0 |
| czhd: CALL czhd : DB m, x for LD A,m : @C TT66 : CALL zixc : DB x (the heads of five screens); czhd tail-jumps to zixc, which reads x at the return address czhd pushed back (plain CALL: the bytes are in the caller's segment); LD L,A : LD H,A before it only for farcheck (zixc's EX (SP),HL passes HL through, which farcheck counts as a read after TT66's far return) | -8 | 0 |
| PDESC: NRU% = 0 makes the 6502's PDL1 scan Y = 0, 255..1, 256 bytes past the 26-entry RUPLA/RUGAL (RUTOK's text); the CPC compared its own bytes there. Of the BBC's (init.hazel &D780-&D899), the entries past 26 that can match (RUGAL AND &7F < 8: 29 of them) share no (system, galaxy) with entries 1-26, so a match there either prints an out-of-table RUTOK token on the BBC (the documented NRU% bug: garbage or a freeze) or goes to PD1 as no match does: the CPC now scans 26..1 (LD E,26), exact wherever the BBC is well defined (found by the coordinator) | +1 | 0 |
Totals: on 19101db cb.py code 68608 -> ~68424; merged with master dae3dd3: cb.py code 66887 (master) -> 66704 (-183),
data 21421 (same); runtime -15 (zto4, gmg6, gmgb); gate POISON=0 59086 (master 59088), live+POISON pass, farcheck 0 /
--all 0; all 36 replayable cov sessions IDENTICAL on the final build (own live masks).
Not taken / left:
- &F4 is still written in other roles' files: 45_hot (2 sites, hot), 43_logic4 (3), 57_gB4a (17: zto4/gmto7x/gmto7s calls and stores), 57_gB4b (1), 57_gB4c (2), 60_frame (5), 22_raster3 (1).  All dead by the argument above: each LD A,n : LD (&F4),A (5 bytes) can go where A is dead after, else the store (3); each CALL zto4 (3 bytes, now a bare RET) can go; CALL gmto7x : @J t can become @J t where t drops no return address, and CALL gmto7s : @J t becomes SCF : @J t.  Worth ~100 bytes and a few NOPs.
- getzp (8040, the &90-&EF swap around disc commands: czosc, NEWBRK) looks removable (the native disc code uses none of &90-&EF and the swap buffer at &0390 is read by nothing else), but zcat prints through CHPR between the swaps, whose ZP writes the swap now discards: needs a check of every ZP byte CHPR and F_CHAR write in &90-&EF (~37 bytes).
- RPROF/WPROF (cpce) over the gate and the cov sessions lists the fixed-RAM bytes written and never read: apart from buffers, SMC slots and VNT3, nothing in these files.

## Ships, frame layer and planet files for size, round 6, 12-13 December 2026 (role shipsB6, fresh eyes, on master af40386)
Files: 64_gB6A 65_gB6B5 66_gB6S 67_gB6F 63_data 30_planet 31_planet2 32_planet3.  Base: cb.py 66704 + 21421, link
"segs" after fixed-hole packing 65298, gate POISON=0 59086.  Angle: round 5's two veins (a constant invariant; dead
6502 state) applied to these files, each proved, not inferred.
(W) the clip window.  R_CL, R_CR, R_CT, R_CB (&0A-&0D, which are Elite's SC, SCH, P, P+1 between frames) are 2, 253,
1, 191 wherever PC_ROWS (f_discs, through rwsrd), R_POLY's 16-bit path (T_POLY: f_ships, ff_lin, fin/detail items,
the hangar's fh_rect), R_LINE / rl_gen (T_LINE: f_lines, f_line8, f_poly2) and R_DOT (T_DOT: f_dots, f_sdot, and
F_PDOT inside T_GAME's PTCLS) run: F_FRAME sets the window at ff5 before any of them, nothing else in the frame
writes SC/SCH/P+1, and P (= R_CT) is written by FMLTU only, which T_GAME puts back (GPCT, 1 in the frame).  Proved
on a trap build (every changed site checked all four bytes and wrote row 31, which stops cpce/cpca, on any other
value): gate live+POISON and all 35 replayable cov sessions IDENTICAL, no trap.  Dead stores: cpce's DSTORE census
(scratch shipsR6_tools: full.sh runs cov replays with DSTORE, dsj.py / dsread.py / dsall.py join them with the gate's
by (file, label, k-th instruction), endonly.py lists stores dead everywhere but each session's last write).  The
census covers flight iterations only: every store taken runs only in flight (frame layer, PF_HOOK, pc_circ).
| change | cb.py bytes | NOPs/iter |
|---|---|---|
| (W) PC_ROWS' cache keys without the window (zck2 / zck3: two 16-bit compares and their two stores at zcmiss); ztlc / ztrc compare with 2 / 253 | -36 | ~-15 |
| (W) 64_gB6A: xok's row clamp (1 / 191), r_cr1 = 254, gba_ck / gba_eg's CL / r_cr1, R_LINE's trivial accept (HL = &FD02 / &BF01), rl_gen's y clamp and its two window words (B0FC / B0FE: &FD02 and &BF01, swapped by the major axis) as immediates | -20 | ~-5 |
| (W) R_DOT's pixel clip (gbr_pc) as immediates, the carry kept at every exit (PTCLS's DORND) | -2 | ~-5 |
| dead by census (no read in the gate or any of the 36 sessions): pf_tilt's &20/&21 leftovers (the z component's m high byte and m>>2 low byte, ~300K stores), r7_go8's RZ_T1 (&21), R_DISC2's strip R_XL (&08); f_ship's f_f (B6 &8FC3: no reader in the port at all) | -26 | ~-7 |
| F_PDOT's R_CT = GPCT (dead once R_DOT's clip is immediates: 122,695 stores in the sessions, none read); pc_circ's &1D = &70 (dead in the gate and in every session but each one's last write) | -10 | ~0 |
| (not kept at the merge) 63_data: f_behind's fb_x .. f_bdx and f_gy (B6 &9795-&979C, &95AB: R5 kept them for PDESC's scan, which cold R5 cut to 26..1; unread now) | -9 data | 0 |
Totals (against master af40386): cb.py code 66704 -> 66610 (-94), data 21421 -> 21412 (-9): -103; link.log segs after
fixed-hole packing 65298 -> 65112 (-186: the data drop moved the partition); gate POISON=0 59086 -> 59049 (-37),
live+POISON pass, farcheck 0 / --all 0 at every step.  By annotation (flight PROF, NOPs/iter): 30_planet 8288.7 ->
8263.2, 31_planet2 870.9 -> 860.6, 32_planet3 1602.3 -> 1597.2, 64_gB6A 49.7 -> 49.0 (65_gB6B5 / 67_gB6F move only by
attribution: R_INIT's piece now lists a neighbour's unit, and the frame wait): about -40, none of the role's 150 spent.
Sessions: the trap build and step 2's build all 35 replayable cov sessions IDENTICAL; final build all 36 sessions/cov IDENTICAL.
Merged with master dda7f28 (raster, logicB4, cold R6): cb.py code 65924 (master) -> 65830 (-94), data 21421 (same);
the shrunk code is mostly fixed-RAM code (the frame layer's low units), so link.log segs after packing stay at
master's 64587 ([2064, 13268, 14848, 13994, 9864, 10549]).  The fb_x .. f_gy drop (-9 fixed data) was linked on the
merge too and moved the packing the wrong way (segs 64721, +134: 4 fewer data chunks fit the fixed holes), so it was
taken out again (it was +- in the round's own layout: 65288 -> 65112); worth retrying on a later layout.  Gate POISON=0
58985 (master) -> 58947 (-38), live+POISON pass, farcheck 0 / --all 0; all 36 cov sessions IDENTICAL on the merged build.
Left / for other roles:
- (W) also holds for code outside these files: 10_platform's r7_pf16 x scan (LD A,(0x0A) / (0x0B): cold), 60_frame's
  gzp / fzq and 22_raster3 (raster) where they still read the window.  With F_PDOT no longer setting R_CT, T_GAME's
  GPCT save / restore (72_gM, 12 bytes) and F_FRAME's window stores (62_frame3) may have no reader left: check with
  the census before taking them.
- Census stores dead in flight but in docked/text code (67_gB6F's LB6_82D8 / LB6_AC5E: LM_22BF/C0/B7, &10; gbf_ct1's
  LB6_80F0; gbf_n8's LB6_8000): the census does not cover docked iterations and those variables have docked readers.
- Stores dead but for one write per session (R_DISC2's LB5_ABD3 at gbr_wr2, 67_gB6F gbf_cd1/cd3's &78/&88/&8A):
  end-of-replay or real snapshot liveness cannot be told apart from the counts; &1D was taken because its replays
  (20 sessions) all stay IDENTICAL.
- 30_planet still carries the source of overrides 32_planet3 pops (A514, A7A4, A94B, A96F, AA05): no bytes.

## Regression: enemy laser beams from a stale gun vertex (13 December 2026, on master af40386)
The Commander Claude driver (build e65b04e1f843 = af40386) failed 5 of 118 sessions with SCREEN differs, game state
matching: s00592 (iter 5686), s00629 (6470), s00633 (8381), s00647 (12640), s00649 (18045).  Each is one red line on
the CPC that the BBC does not draw (s00592: rear view, from the top-left corner; s00629: left view, near the bottom),
left for two iterations (the two buffers): an enemy's laser beam.  Bisected over master (replays with the sessions'
live.dead): 19101db, 0d513f6, a619f8e, 717ddfc, fb57fa6 (cold R5) IDENTICAL; 16bb734 (logicB4 R5 step 2) and every
build after it differ at the same iteration.
Cause: 16bb734 dropped LL9's two stores of &FF, &FF to the gun vertex's XX3 entry (&100 + byte #6 of the blueprint,
54_b4y, LB4_ABDE) as "never read (dead-store census)".  They are read: H_EE31 (72_gM LM_288E) takes the beam's start
from that entry when the ship is firing at us (bit 6 of byte #31) and draws no beam if either byte is still &FF, i.e.
if H_LL42's one-vertex part 6 (F_GUN / LL48G) did not project the gun vertex because its faces are all hidden.  When
the gun vertex is visible part 6 rewrites the entry before H_EE31 reads it, and when the ship is not firing nothing
reads it, so in the gate and the census sessions every mark was overwritten or unread: the census proves a store dead
only on the paths that ran, and the reading path here (firing with the gun vertex hidden) is rare.  Without the mark
XX3 holds whatever an earlier ship or vertex left there, and the CPC drew a beam from it.  XX3 (&0100) is not in the
compared state, so only the screen showed it.  Fix: the two stores back (LD L,A : LD H,1 : LD (HL),255 : INC HL :
LD (HL),255; T stays unstored): cb.py code 66704 -> 66712 (+8), gate POISON=0 59086 (same),
live+POISON pass, farcheck 0 / --all 0.  The commit's other drops (T there, CNT, LL17's Q/R,
the cloud's COL) were not involved: the five sessions are IDENTICAL with only this change.
Lesson for census-based removals: a store whose readers all sit behind a condition (a flag, a "not overwritten" case)
needs the condition reasoned about, not just counted; a sentinel (a value written so that a later "was it updated?"
test can see that it was not) is never dead.
cov mn2 with POISON=1 (STATE differs at 6457: fuel QQ14, cargo, FRIN) is not a game bug and not from the size grind:
it fails the same way on 19101db, a619f8e, 717ddfc, 16bb734 and af40386, and is IDENTICAL without POISON.  Narrowed
with a scratch cpce (poison only at one iteration, only chosen bytes; log the first read of each poisoned byte): the
bytes are QQ8 (&DF, read by TT18 at the hyperspace's end, LB7c_901A) and QQ3-QQ5 (&D8-&DA, read by czqq2 just
after).  The BBC reads them too, at the same point (replay_bbc RWATCH: TT18's SBC QQ8 at it 6457 before any write),
yet the mask had QQ8 dead from 6363 to 9470.  livemask.mjs ignores the zero page that F_FRAME keeps and restores
(&06-&27, &D2-&E1 but LSX) from ff1 to the instruction after the restore's last STA &27 (B6 873E), and closed the
window only on a hook at exactly that address; jsbeeb sometimes calls no instruction hook (an execute() slice starting
there: the same thing bfbfa21 fixed for ff1's opening), so the window stayed open into the game's next iteration
and TT18's read went unseen.  Fix (harness): the window also closes at any instruction of the straight-line tail
from 873E to f_reset.  The remade mask (LMDBG=223: snaps 6363..6456 now resolve as the read at 9020) differs from
the old one in 386 bits (376 dead -> live); mn2 with it and POISON=1 is IDENTICAL through 12000 iterations.  Other
sessions' masks may hold the same kind of hole (a POISON-only failure on &06-&27 or &D2-&E1): remake them with this
livemask.mjs.
## Cold code R6: getzp, dead 6502 leftovers by an all-iterations census, dead loops and trampolines (role cold, round 6, 13 December 2026, on master af40386)
Files: 70_cold 72_gM 10_platform 11_disc.  Leads from R5 first (getzp, 914D), then R5's dead-state technique on
72_gM and 70_cold.  Tools (scratch coldR6_w, coldR6_emu): cpce/cpca with two local options (not committed):
ZPWIN=addr (every write/read of &90-&EF while getzp's swap is in force, i.e. between the two swaps; the toggle is
getzp's first store, &0390) and DSALL=1 (the DSTORE census counts every iteration, not only flight ones, so docked and
UI code are covered too); dsq.py joins the gate's and the 36 cov sessions' censuses per store instruction of these files
(w = bytes written, d = dead, recorded readers); liveall.py counts, per snapshot byte, the snapshots where it is live.
| change | cb.py code | gate POISON=0 |
|---|---|---|
| master af40386 | 66704 | 59086 |
| getzp (B7c 8040) gone, with czosc's two calls around DOSCLI and NEWBRK's: on the CPC nothing between the two swaps touches &90-&EF (DOSCLI, zdos, zcat's CHPR / F_CHAR / glyph path; by hand, and ZPWIN over all 36 cov sessions: 0 writes, 0 reads in 135 swap windows), so the pair is the identity on the game's zero page.  getzp's exit A = 9 / X = &F0 is reloaded at every site before a read; its carry (set) is kept by DOSCLI's new SCF; its Y was the BBC MOS's &EF byte (not reproducible, unread).  It also ends a latent hazard: link.py puts fixed code and data at &0380-&03FF (57_gB4c's PLUT gc_pu*, 50_b4's B83A in this layout) and the swap overwrote it for every disc command.  GC2 (914D) loads its callers' common A = QQ29, Q = A itself; SVE's store of X to the BBC's stack byte (LM_2F55, unread); NEWBRK's LD A,4; rfile's X keep (LD A,C / LD C,A) | 66647 (-57) | 59086 |
| dead 6502 leftovers (live masks dead at every snapshot of every session, no reader in the gate's and 36 sessions' all-iteration census, each read by hand): BOMBOFF's line loop (below), MLS1's P = X and MLU2's P = A AND &7F (every exit writes P; 2.0M and 0.5M dead writes in the sessions), STARS6's YY / YY+1 / ZZ (rewritten before any read), TT111's S, LCASH's T1, GC2's P, TT16's QQ19 / QQ19+1, TT182's K+1, SVE's K..K+3 (the checksum bytes), the title loop's first LM_2F1C = 0, T_KPRE's two &F4 stores (missed in R5), the polygon x scan's RZ_T0 (10_platform), the dashboard clear's SC = &7000 (10_platform), rfile's Y = 255 | 66530 (-117) | 59084 |
| BOMBOFF (M 3603): with QQ11 = 0 (its own test) and GFORCE = 0 (non-zero only inside HFS1, which never calls it), H_LL's hook LM_2953 always returned at once, so the 10-point line loop drew nothing and only made X1..Y2 / XX12 (dead): loop and hook gone, exit A = Y = 10, Z and carry set as the loop left them (BOMBL2's DORND reads the carry); the lightning is F_BOMB's | (in the row above) | |
| G_ trampolines with one caller whose exit A = 4 / N Z is unread: G_BOMB (274B; H_BOMB jumps to F_BOMB, which reads no A), G_HANGAR (2772; HALL calls F_HANGAR, reads no A; DORND next reads only the carry, the same), G_LL42 / G_EE31 (26AB / 26BE; H_EE31 calls F_ itself: gmhee9 reloads A and the flags, LL9's bzlogk starts with OR A) | 66506 (-24) | 59086 |
Totals: cb.py code 66704 -> 66506 (-198), data 21421 (same); link.log segs after fixed-hole packing 65298 -> 65249
(layout: the packing moved 2143 bytes here, 2671 on master); runtime unchanged (87 bytes free in this layout).
Gate POISON=0 59086 -> 59086 (the MLS1 / MLU2 / STARS6 / TT111 stores: a few NOPs saved, within layout noise), live+POISON
pass; farcheck 0 / --all 0 at each step.
Not taken / left:
- census "dead" in the gate alone is weak evidence: T_KFRAME's tA store (LM_24D4) and TT123's first QQ19+4 store (8BD2)
  were all-dead in the gate yet have readers on rare paths (gmtkf7; the overflow exits); both kept.  Kept too though
  all-dead in the 36 sessions: game-state stores (RES2's QQ12, DFAULT's QQ11, the sun heap's LSX2/LSY2 = &FF, LAUN's
  &087A, the sell screen's QQ17 = 0, TT213's XC = 0) and the docking computer's RAT2 = 0 (gmph3: TACTICS' gmt11 can read it).
- the other G_ trampolines (2698, 26D1, 26E4, 26F1, 2712, 2725, 2765) return gback's A = 4 / N Z into callers in 57_gB4c
  or through hook tails whose readers were not traced (2712's caller reads A); ~6 bytes each where it holds.
- z80flow dead_insn findings left: B/D zeroings (unsound after LDIR), the FDC's INC C (port), Y/X exits feeding other
  roles' callees (1 byte each).
Sessions on the final build (f92911e's tree, frozen): all 36 replayable cov sessions IDENTICAL with POISON=1 except mn2,
which differs from iteration 6457 with POISON=1 on master af40386's build too (the same bytes: FRIN, QQ14, the cargo;
a master POISON sensitivity to look at, not this round's), and is IDENTICAL without POISON on this build.  Earlier:
sc1 sv2 dd1 IDENTICAL on step 1, and the census run (base build, ZPWIN + DSALL) IDENTICAL on all 36.
## Raster and frame files for size, round 6, 13 December 2026 (role raster R6, fresh eyes, on master af40386)
Files: 20_raster 21_raster2 22_raster3 60_frame 61_frame2 62_frame3.  Angle: dead 6502 / CPC state (the round-5 method:
the gate's and every cov session's dead-store census, cpce DSTORE, on af40386's build: 36 sessions, scratch
rasterR6_tools dsrun.sh / dsj.py / dsall.sh), dead registers (tools/z80flow findings, each checked at its exact
elite.asm line, one pass at a time, re-run between passes), the constant clip window (raster R5's (W)) where it was
still read, and F_FRAME's zero-page keep (a scratch cpce census, ZPR, below).
| change | cb.py code | NOPs/iter |
|---|---|---|
| &F4 (the handed-over lead; dead on the CPC, cold R5) and tA leftovers: the sight's T_SPAN call (fzsg_spn: KMODE test by BIT 7,(HL), R_SPAN by tail @J, no &F4 / tA writes; _hzT / _hzTk gone), H_CIRC's LD A,4 : LD (&F4),A, R_SETBUF's closing &F4 = 5 (no caller reads A: its RET Z exit already returns A = buffer), gz_mdy's LD A,E (every caller loads A after) and its K-mode CALL / RET as a tail @J | -36 | ~-2 |
| (W) the window read from &0A-&0D where it is still F_FRAME's constant: zstrow (the stars' general path; B and L dead at its exits) and f_text1's fzt_clipx (CL 2 / CR 253 through HL = 8) | -16 | ~0 |
| z80flow dead / redundant register writes, three passes (each checked at its exact line): LD B,0 / LD D,B / LD D,0 exits and set-ups callers never read (rzp/rzq/rzm1/rzl1 paths, tzdg, zl_end, fzhwt, fzgm, fzt2x, f_discdirty's D and carry, gzsh, f_col, fzq_go, hzp_clc, zse_x, zps), dead loads (fdk_b, LD E,A and LD A,(23) before LB5d_8784, which reads neither, LD L,C, LD B,A x2, XOR A, DEC A, OR A, SCF), LD BC,n / LD HL,n with B or H known (LD C,n / LD L,n / LD H,n), _fzloop's LD C,12 | ~-120 | ~-20 |
| dead stores (census: no reader in the gate or any of the 36 sessions, and the code after each read to see why): f_sdot's division leftovers (0x22) / (0x24) (gzsd_div ends in RET; B already 0), f_text2's fz_i on its fast and empty exits, gzsh's (0xDA) (the next ship's gbf_s1 sets it first), hzp_clc's (0x22) / (0x23) (gzp_e8c takes registers), f_disc2's (0xE0), the raster's (22) at rzsg_last / tzdg_nd (its only readers, LB5d_8493 and LB5_9762, follow their own writes) and (23) at rzl1_ch (rz2 takes the row in C; the loop's other paths write (23) before rzl1_rl reads it), the sight's (7) (its spans are on row 96: R_SPAN reads (6)), R_STARERASE's R_SK[buffer] = 0 (R_STARPLOT, called every frame after it, rewrites it before the next erase) | -48 | ~-15 |
| rzp_rq (rzp_rp's twin) gone, its jumps to rzp_rp; rzp_nq into hole 5's spare room (JR -> JP Z: +1 each); the hole sizes of rzp_rp (8 -> 4) and rzm1_rl2 (9 -> 7) | -8 | ~+1 |
| F_FRAME's zero-page keep (scratch cpce ZPR: per byte, the restores that changed the value, then whether anything but the next keep read it, or the gate's / session's live mask kept it, before the next write): &0E, &11, &22, &23 never; 17 words -> 15 (&0F in place of &0E and &10, &22 gone) | -16 | ~-34 |
Totals (commit below): cb.py code 66704 -> 66467 (-237), data 21421 (same); link.log segs after fixed-hole packing
65298 -> 64989 (-309); gate POISON=0 59086 -> 59011 (-75), live+POISON pass, farcheck 0 / --all 0; all 36
replayable cov sessions IDENTICAL on the final build (own live masks).  No NOPs spent: the role's budget is untouched.
Pitfall met: z80flow's "dead" finding names an elite.asm line; reading it off a context window centred by eye picked
the wrong one of two identical "LD A,IYH / JR gzs_p<k>" (gzs_p2 reads A: n + cx), and the gate showed a full-width
disc row at iteration 782.  Check each finding at its exact line (sed -n LINEp) before editing.
Checked and left:
- H_CIRC's LSX2 / STP / CNT (hcpl_9, hcz_1): read in some sessions (11 of 138,541 writes) - kept.
- rzp's (23) (rzpst reads it), R_WL / R_WR stores in rz2 (the text overlay and the sight read them), f_col's fixed
  colours (LB6_921E: line / polygon code reads them), hzsh_z1's table clear: live.
- F_FRAME's other kept words: &07..&09, &0F/&10, &12/&13, &1E..&21, &24..&26, &D2..&E1 are changed by the frame and
  then live (at a gate snapshot, or read: &D2 by game code at 4:DE9E in cr2/cr3).  They are written by frame code in
  shipsB6's files as well as these (R_COL*, R_XL/XR, fz_*): moving the frame's zero-page workspace to non-snapshot
  RAM (the Z80 gains nothing from zero page) would drop the whole keep/restore (15 words, 120 bytes, ~250 NOPs/iter),
  but it needs both roles' files at once: a lead.
- label-relative "LD HL,x -> LD L,LOW(x)" redundant loads (H equal only by layout): not taken.
## Flight logic, ship AI, lighting, dials and B4 for size, round 6 (role logicB4, fresh eyes, 12 December 2026, on master af40386)
Files as rounds 3-5.  Angles: the handed-over dead BBC bank state (&F4), dead stores in cold/docked code (cpce's
DSTORE census run over ALL code, not only flight: a scratch cpce with DSALL=1, on the gate and four docked sessions,
each candidate then read by hand; snapshot liveness of each byte over every cov session's live.dead and the gate's
masks, scratch logicR6_tools/liveany.py), and invariants (QQ11 = 0 / GFORCE = 0 at a hook makes its fallback dead).
| change | cb.py bytes (~) | NOPs/iter |
|---|---|---|
| &F4: every store and every zto4 / gmto7x / gmto7s call in these files gone (57_gB4a 16, 57_gB4b 2 incl. crlf's LD HL,244, 57_gB4c 2, 43_logic4's tback and T_* trampolines, 45_hot's G_FRAME).  CALL gmto7x : @J t is @J t (no target drops its own return address: a hook's PLA:PLA drops only the hook's frame), CALL gmto7s is SCF.  No caller of zto4 / gmto7x / gmto7s is left in these files | -121 | ~-3 |
| SIGHT: reached only with QQ11 = 0 (both LOOK1 paths call TT66 with A = 0) and GFORCE = 0, so H_SIGHT always records and drops: the COL / sightcol / QQ19+2 / two TT15 calls after it are dead (QQ19, QQ19+1 kept: live in the gate) | -47 | 0 |
| LASLI / LASLI2: likewise H_LASLI2 drops unless QQ11 OR GFORCE <> 0, and the 6502's own drawing after it needs QQ11 = 0, so GFORCE <> 0 (HFS1 only): gone | -54 | 0 |
| MLOOP's flight path (hk_l3, QQ11 = 0 there): LABEL_3's QQ11 AND &C0 test and its HME1 call | -12 | 0 |
| SHAND (gc_shp): its &1DDB-&1DDE scratch (in no snapshot, read only there) in registers / on the stack | -16 | ~0 |
| dead stores (census + liveness + hand check): CHPR's SC2 (&0E; &0F stays: live in the gate), LOOK1's VNT3+1, hdA (M 2F54, PIXEL's H_DOT copy), DOT's Y1, Ze's T1, KILLSHP's SC, czscan_e's COL, the dials' &0CC1 (never read), SCAN's &0CC7 | -45 | ~-3 |
| small structure: TT66's VIEW OR &60 by SET 5/6 (carry kept for TT27); ddot's row step by SCAN's bzrow; KILLSHP's two UNIV lookups as cz4gp; TAS2's W from the loaded registers (was a second pass over memory); ls_seed's sum of squares as a loop over IX | -53 | ~+1 |
Totals: cb.py code 66704 -> 66362 (-342), data 21421 (same); link.log segs after fixed-hole packing 65330 -> 65112
(layout); gate POISON=0 59086 -> 59064 (-22), live+POISON pass, farcheck 0 / --all 0; all 36 replayable cov sessions
IDENTICAL on this build (own live masks).
Checked and left: the census is biased by the agent's configuration (the cov sessions fly with the joystick: DOKEY's
autopilot JSTX/JSTY stores look dead there but M% reads them on the keyboard), so every candidate was argued by hand;
left as live or unprovable: PTCLS's fallback after H_PTCLS (QQ11 <> 0 in flight is possible: charts), BOMBOFF reads
the face loop's XX12 leftover (czfx stores stay), RAND+3 at PTCLS's exit, BOX's XC, TT66's DTW2 and LSP, WPSHPS's
LSP, MVT3's K+3, ZES's SCH (moving it to the slow path saves no bytes).  The runtime's zto4 / gmto7x / gmto7s now have
callers only in 72_gM (cold's).
Second step (z80flow findings on the first step's build, applied by hand, plus a tail call): G_FRAME tail-jumps to
F_FRAME (@J; F_FRAME saves and restores SP, drops no return address); dead C / D / B loads (54_b4y's two LD C,&FF after
the LDIRs into TAS2 / ls_rot: TAS2 now loads BC itself; LL28's LD D,0; MVT3's LD B,0 after its DJNZ loops; SUNUP's DEC C;
DIALS' gen path LD C,A); the stardust head's LD A,0 -> XOR A (flags dead); DOKEY's LD HL,LM_2F1A -> LD L (H set two
lines up, no label reached by a jump).  Left: the JP -> JR and LD HL -> LD L findings across override boundaries or
entry labels, and the B zeroing inside the @ACC macro.  cb.py code 66362 -> 66351; segs after packing 65112 -> 65107;
gate POISON=0 59062, live+POISON pass, farcheck 0 / --all 0; all 36 replayable cov sessions IDENTICAL.
Round 6 totals against master af40386: cb.py code 66704 -> 66351 (-353), data 21421 (same); segs 65330 -> 65107 (-223,
layout); gate POISON=0 59086 -> 59062 (-24): none of the role's 150-NOP budget spent.
## Cold code R7: the G_ trampolines, dead bank loads, r7_pf16's window (role cold, round 7, 13 December 2026, on master cfda99d)
Files: 72_gM 10_platform, and src/rt.asm's gmg6/gmg6a/gmgb (removed).  Leads from ROUND7.md first.
| change | cb.py code | gate POISON=0 |
|---|---|---|
| master cfda99d | 65830 | 58947 |
| the last G_ trampolines (G_SHIP 2698, G_PDOT 26D1, G_CLOUD 26E4, G_DIRECT 26F1, G_PLANET 2712, G_SHPPT 2725, G_DSTAR 2765, G_HANGAR 27D0), gback (267B) and rt.asm's gmg6/gmg6a/gmgb: every caller calls F_ itself (2698/26D1/2725 by LALIAS: their callers are 57_gB4c's).  Going direct keeps A in and the carry out; only A and S/Z out change (gback's A = 4 / NZ), and each reader was traced to a write first (72_gM's comment lists them: S_SHIP -> H_LL42's PLA path; PIXEL's dot path only from PTCLR with QQ11 = 0; SHPPT -> LSCLR -> LL9's callers; DOEXP's two hooks; TTX66 -> ZES1; G_DSTAR's PXOFF tail only with QQ11 <> 0 (pxpat) into FLIP / nWq; HALL's caller).  G_PLANET's caller (H_SUN) does read A: LD A,4 after its POP AF.  F_CLOUD, F_DSTAR, F_DIRECT, F_HANGAR read no A, so gmg6a's / the LD A,6 loads went too; H_PTCLS drops its frame before tail-jumping F_CLOUD; H_PTCLSE/hso8 clear the carry by OR A | (below) | 58940 |
| r7_pf16's x scan (10_platform, A 86B7): R_CL / R_CR as immediates 2 / 253 (R_POLY runs only in F_FRAME's drawing, after its window set-up: 64_gB6A R6), the codes in B (0 on entry from gzp's DJNZ), D E untouched (no PUSH/POP DE), the in-window case falls into the right-side SET | (in the row above: -75 for both) | |
| dead A loads before bank calls (the 6502's bank numbers): T_FLARE's LD A,6 (R_FLARE starts LD A,E), T_KOFF's / T_KCOMMIT's LD A,5 (k_clear, k_commit read no A and set it), T_KPRE's LD C,7 (z80flow: C dead in k_pre); T_GAME's GPX by AND 4 without the PUSH AF / POP AF carry dance (PTCLR and LL42P read no carry first) | 65745 | 58940 |
| z80flow findings read by hand: two JP LM_746C as JR (plain JPs between TT14's pieces, already bound), gclr's LD C,B (C = 0 from its loop), the keyboard RTX's last INC D (10_platform) | 65740 | 58938 |
Totals: cb.py code 65830 -> 65740 (-90), data 21421 (same); runtime -13 (gmg6/gmg6a/gmgb; 121 bytes free in this
layout); link.log segs after fixed-hole packing 64587 -> 64652 (+65: layout; the step-2 build packed to 64386).  Gate
POISON=0 58947 -> 58938 (-9: G_SHIP is 0.12 calls/iter, each trampoline ~25 NOPs), live+POISON pass; farcheck 0 /
--all 0.  Sessions: all 36 replayable cov sessions IDENTICAL on the final build (own live masks); 14 of them also on
the trampoline build.
Not taken / left:
- T_GAME's GPCT save/restore (12 B): not dead.  R_DISCROWS (B5d 8019, 20_raster) reads R_CT / R_CB (&0C/&0D) by
  LD HL,12 : CP (HL) in f_discs, after a T_GAME in the same frame (a scratch cpce, TGW: 1136 reads in the gate before
  any write of &0C), and a writer of &0C is reachable under T_GAME (B4 9407's divide, LD (12),A, by a crude call-graph walk
  from PTCLR and LL42P), though the gate never took it (0 of 1136 returns changed &0C).  To drop it, first make
  R_DISCROWS's clip immediates (1, 191) like R_POLY's (raster's file), then nothing reads &0C in the frame.
- 72_gM's gmph22 LD C,L (X = 1 exit, z80flow dead: 1 byte), the B/D zeroings, the partial loads (layout).
## F_FRAME's zero-page keep: the frame's scratch out of the game's zero page, round 7, 13 December 2026 (role frameZP, on master cfda99d)
Files: 20_raster 60_frame 61_frame2 65_gB6B5 66_gB6S 67_gB6F (the keep itself in 60_frame's _hzw).  F_FRAME kept 15
zero-page words on the stack round its body (LD HL,(zp) / PUSH HL ... POP HL / LD (zp),HL: 8 bytes, 17 NOPs a word, once
an iteration) because the frame layer (BBC: f_zsv) uses the game's zero page as scratch.  On the Z80 zero page is no
faster, so the frame's own bytes moved to the page-0 tail &E4-&FC, which nothing else on the CPC reads or writes (the
BBC's compared zero page ends at &E3; elite.asm names no address there but the disc code's &FD/&FE; the census below
saw no other access), and their words left the keep.  Still page 0: the H = 0 and L-relative accesses (LD HL,0xDE :
INC (HL), fzt_clipx's LD HL,8 : INC L, gbs_sd5's LD L,0x08, B0C0's LD HL,8 : CP (HL)) work unchanged.
Map: R_XL/R_XR &08/&09 -> &E6/&E7; FZ &D4-&E1 -> &EF-&FC (+&1B: fz_q, fz_dl, fz_ft, fz_dt, fz_i, fz_n, fz_t, fz_u);
f_dots' cloud pointer &D2 -> &F3 (&D8/&D9's slot).  &E4/&E5 are left for R_COLE/R_COLO (below).
Proof (scratch cpce/cpca ZPF census: every access to &06-&27 and &D2-&FC by PC, flagged in or out of the window
LB6_85C6 .. LB6_8649, with reads before the window's first write counted; on the build before: the gate and 9 cov
sessions; after: the gate (9990 windows) and all 36 cov sessions plus s00592/s00633 (311,822 windows in all, every
replay IDENTICAL)): no code site runs both in and out of the window; every in-window
access to the moved bytes is a frame-layer site in these files (none from game code called inside the frame: LL42P
through f_proj, PTCLS / F_PDOT through f_dots' clouds); no in-window read precedes the frame's write; after the change
nothing touches &08/&09 or &D2-&E1 inside the window and only the frame touches &E6-&FC, only inside it.
| change | cb.py code | NOPs/iter |
|---|---|---|
| keep 15 words -> 7 (&08, &D2, &D4, &D6, &DA, &DC, &DE, &E0 gone): the sites remapped (88 lines, sizes unchanged) | -64 | -128 |
| (after merging master 457f306) R_DISCROWS (B5d 8019, 20_raster) clips R_NDT/R_NDB to the window as immediates (1, 191): in the window nothing but ff5 writes &0D, and &0C only T_GAME's put-back of what it kept (census); R_DISCROWS runs only in the window.  No frame code reads &0C/&0D now (cold's lead: T_GAME's GPCT keep in 72_gM can go) | 0 | ~-1 |
Left (each needs a file this role does not own, or is the game's): &06 (R_COLE/R_COLO: 57_gB4c's k_pre gk_t1 reads
them in the window -- one line, LD HL,(0x06) -> LD HL,(0xE4), then the frame's six (6)/(7) sites and the word go:
-8 bytes, ~-17 NOPs); &12 (&10-&13: the planet's crossing list, 30_planet's _Z zlt, and 57_gB4c's k_ code gk_settle /
gk_full write them in the window); &0F (&0E/&0F, the disc colours: the raster reads them before gzds5 writes them in
thousands of windows -- the game's bytes, read as the BBC reads them -- and &10 as above); &1E, &20, &24, &26: game code
inside the window writes them (50_b4's LL9 projection bzxt16 / czk0z, 45_hot's zj204, 70_cold's circle czcr*, 57_gB4c).
Totals against master 457f306 (merged): cb.py code 65740 -> 65676 (-64), data 21421 (same); segs after packing 64652
(same: the bytes went to alignment pad in this layout); gate POISON=0 58938 -> 58809 (-129), live+POISON pass, farcheck
0 / --all 0; all 36 cov sessions and s00592 / s00633 IDENTICAL (emu/cpca, own live masks).  No NOPs spent.
Follow-up (72_gM, the cold role finished): T_GAME's GPCT keep of R_CT (&0C) round the game call (LD A,(12) : LD
(LM_22BC),A ... LD A,(LM_22BC) : LD (12),A) gone: no frame code reads &0C now, and the census saw no in-window access to
&0C but ff5's write and this keep.  cb.py code 65676 -> 65664 (-12); gate POISON=0 58809 -> 58807, live+POISON pass,
farcheck 0 / --all 0; all 36 cov sessions and s00592 / s00633 IDENTICAL.

## Flight logic, ship AI, lighting, dials and B4 for size, round 7 (role logicB4, fresh eyes, 13 December 2026, on master cfda99d)
Files as rounds 3-6.  Angle: structure, not stores (no store was removed this round).  Tools (scratch logicR7_tools):
tails.py (identical instruction tails ending in RET / JP / JR in these files, with exec counts), simblk.py / simnum.py
(longest common instruction runs anywhere, the second modulo constants), jpjr.py (JP / JP cc whose target is in the
same segment within JR range), tailcall.py (CALL x : RET), rng.py (bytes / cold bytes per override range); priced by
flight-only PROF/PROFCNT as before (ann.py, cmpf.py).
| change | cb.py bytes (~) | NOPs/iter (annotation) |
|---|---|---|
| stardust (40_logic): lz_z8 was a whole copy of lz_o8t (and its lz_yro / lz_ksto / lz_kcto exits) with A = D first: now LD A,D : JR lz_o8t (+3 NOPs a star there, ~2/iter); lz_o8t's block moved right after _exit, so its exits reach lz_yr / lz_kst / lz_kct by JR, and lz_yro (identical to lz_yr) is gone; lz_pr's two screen-x cases share one tail (CPL : ADD A,&61 is NEG : ADD A,&60); lz_poff jumps to lz_yr's lz_off | -151 | +7 |
| stardust DVID4 cache mzdc: 64 entries 4 bytes apart of which only two were ever used: 2 bytes apart now (DS 256 -> DS 128; one ADD A,A and two INC HL less on lz_dvs) | -131 | -4 |
| stardust: lz_b8 (an unreachable SMC slot after lz_b7's JP) and mzs's patch of it | -5 | 0 |
| LL9 (50_b4) z / x / y scaling: hi in 4..7 is one left shift then czvq4's >> 4 (bzv57s's own >> 3 gone, +14 NOPs at 0.16/iter); hi >= 16 by a loop (czshl: shift until A's top bit) for the three unrolled steps (+10 NOPs at 0.27/iter) | -45 | +5 |
| dzm24's m = 13 ends in dzsha (JP), m = 12 in dzmm8's last two shifts (JR dzmm8s): +3 NOPs a call (0.42, 0.55 calls/iter) | -20 | +3 |
| PROJ: y < 0 shares y >= 0's tail (czpjt) | -9 | +1.6 |
| JP -> JR inside one override (same timing taken, faster untaken): _cz8 and _czmvt3's (MVEIT), czmv2, czv4 / czv4b / their zero tests, the ship MVS5 heads, MVS5's subtract copies, DIALS' gen test, stardust lz_b7 and lz_o8t's exit | -20 | ~-1 |
| MU8K (53_b4misc, B4 9054): the same computation as MU8 (M 7F8A: same operands, same A, C, HL = 124, D = 0 out), now @J LM_7F8A (its only caller is PIX1's B4 8915, not in the gate) | -56 | 0 |
| SPS1 (54_b4y) jumps into TAS2's own W computation (bzta0) | -12 | 0 |
| GINF (57_gB4b's B4 9629) is CALL cz4gp : INF = HL, in 57_gB4a | -8 | 0 |
| OOPS: the fore / aft shield through HL (one compare / store path) | -17 | 0 |
| CLIP's point swap (gc_x117) by a 4-byte loop (C is dead there) | -11 | 0 |
| gb80 (QQ17 = &80 : RET, 57_gB4b) called from TT102's A2BA, 8CB3, TT66's B9FB and 9637 | -8 | 0 |
| LOOK1 / LQ's hook test (gc_lqh) shared; ZES's exit (zes_x), BOX's exit (gc_bl9), k_settle's row store (gk_st), czdl6 / czdlK's last store shared | -17 | 0 |
| DASC's separator test by CPIR over hds_t (5 bytes after CHPR's JP, its own override; farcheck would report XSEG if a layout split them) | -5 | 0 |
Totals: cb.py code 65830 -> 65314 (-516), data 21421 (same); segs after fixed-hole packing 64587 -> 64031 (-556); gate POISON=0 58947 -> 58946 (by annotation these files about -5 NOPs/iter, the stardust +3, mzdc -4, LL9 +5: none of the role budget spent), live+POISON pass, farcheck 0 / --all 0; all 36 replayable cov sessions and regress s00592 s00629 s00633 IDENTICAL on the final build (own live masks).
Merged with master 457f306 (cold R7): the lighting set-up (45_hot, B4 BC1C) asserted that its fix0 workspace LB4_BE4E..
LB4_BE61 sits in one page (8-bit L steps), and the merged layout put it across &BF00: the code now uses 16-bit pointer
loads and steps (+5 bytes, the assertion gone).  Against master 457f306: cb.py code 65740 -> 65227 (-513), data 21421;
segs after fixed-hole packing 64652 -> 64127 (-525); gate POISON=0 58938 -> 58951 (+13, layout: these files about -5 by
annotation), live+POISON pass, farcheck 0 / --all 0; all 36 replayable cov sessions and regress s00592 s00629 s00633
IDENTICAL on the merged build.
Merged with master 0b8de83 (frameZP R7 and its T_GAME follow-up): cb.py code 65664 -> 65151 (-513), data 21421; segs
after fixed-hole packing 64652 -> 64022 (-630); gate POISON=0 58807 -> 58821 (+14, layout), live+POISON pass, farcheck
0 / --all 0; all 36 replayable cov sessions (s36f has no events.txt) and regress s00592 s00629 s00633 IDENTICAL on this
build.
Left (frameZP's lead): k_pre's gk_t1 (57_gB4c) reads R_COLE/R_COLO at &06 inside the F_FRAME window.  Moving it to &E4
alone is not enough to drop &06 from F_FRAME's keep: every frame-layer access to R_COLE/R_COLO must move with it -- about
25 (6) / (7) sites in 20_raster, 60_frame, 61_frame2, 65_gB6B5, 66_gB6S and 67_gB6F (frame-layer files), each needing
the frameZP census argument (in-window only, no game code in the window reading or writing them).  Not done here.
Checked and left: hot copies that a shared routine or loop would price under 5 B/NOP (NORM's three TIS divisions ~2.7, MVEIT's quarter-square products ~1.9, MALW's LDI copies ~1.2, the stardust's mz4 / mz5 chains ~1.2, DVL3's unroll ~2.5, SPS2's quotient table by multiply ~1.8, PROJ's two coordinates by one routine ~4.4, the zmw_n0 / zmw_pl tails ~2.5); LB4_B9BF's @C LM_291C : RET is not a tail call (H_ hook: zdrop drops its caller's frame); KILLSHP / NWSHP's "counted ship" test as a predicate (bigger); k_settle's two gk_full halves as a loop (-3).
## Ships, frame layer and planet files for size, round 8, 13 December 2026 (role shipsB6, fresh eyes, on master 0b8de83)
Files: 64_gB6A 65_gB6B5 66_gB6S 67_gB6F 63_data 30_planet 31_planet2 32_planet3.  Base: cb.py code 65664 + 21421, link
"segs" after fixed-hole packing 64652, gate POISON=0 58807.  Angle: with ~1,500 NOPs of headroom, code that runs
0.002-0.05 times an iteration can be slowed a lot for bytes (5 B/NOP at 0.02 calls/iter allows ~10 NOPs a call per byte),
so look there for a fast path that duplicates a general one, and drop the fast path.  Two found in 64_gB6A (map A runs
0.02-0.05/iter but xok's scan, 0.15-0.34): each proved equal on every input it takes, then gated and replayed.
| change | cb.py code | NOPs/iter (64_gB6A by annotation) |
|---|---|---|
| R_LINE: every line by rl_gen (the clipped set-up).  The BBC sends a line with all four ends inside the window (2..253, 1..191, high bytes 0) to rl_line; rl_gen gives it the same set-up exactly: its clips are no-ops (rl_i = 0, rl_j = d, q = 0, r = h = d DIV 2, so l_e = d DIV 2 - d as rl_lstart's), the same major axis (x on a tie, both), the same start end (the lower major coordinate, vertex 0 on a tie), l_k (the signs of dx, dy against rl_line's compares after its swap: equal also for dx or dy = 0), l_n = d + 1 (0 for 256), l_a / l_b, and the same row range update; it does not write rl_line's l_x1/l_y1 (&1A/&1B: the frame's leftovers there are unread, raster R6's keep census).  rl_line (A 8DD2-8E46) is an empty override; R_LINE's trivial-accept test and gba_lck gone | -187 | +17 (0.043 lines/iter, ~400 NOPs more a line) |
| r7_e16: every edge by the 16-bit stepper (gba_eg).  r7_go8s / r7_go8 (A 83CE-842A, the 8-bit stepper: edges inside the window, and gba_egw's rest of an edge once inside) gave the same x for every row: x stays in 2..254 there, so gba_eg's clamps never fire (x = 254 moving right fills 254, the true value; moving left steps on), and its 8-bit sums are the 16-bit ones' low bytes (edy, eb < 256 when edy's high byte is 0; ea's high byte only extends its sign); the rows, the first x (RZ_SA) and TA are the same.  gba_ck, the T4 (&24) flag, gba_egin's test and gba_egw gone; r7_go8 an empty override | -161 | +12 (0.16 rows/iter, ~70 NOPs more a row) |
| f_enter (67_gB6F 878C): the border copy through F_HW/F_HW2 in one pass each way (all 448 bytes: line 0, then byte columns 0 and 63 of every line), not 24 row-sized passes; the direction by two patched opcodes in gbf_nx (LD A,(HL) : LD (DE),A or LD A,(DE) : LD (HL),A).  F_HW's contents after it are rebuilt (f_enter2 clears f_hwr / f_hw2r, as the BBC), and B6 is not compared | -60 | ~0 (once in the gate) |
| text map: f_char1, f_delchar0 and f_drule share gbf_cl (f_row = Y, f_cell, f_tmget); f_lasers' four lines as a loop over a 5-byte table (;- keeps it in the unit); gbf_it's line item copies its two vertices by fpo_ld (gbf_pl) | -29 | ~0 |
| 63_data: f_behind's copies fb_x .. f_bdx and f_gy (B6 &9795-&979C, &95AB) dropped again (R6 took the drop out on its merge only because that layout packed worse; nothing reads them since cold R5's PDESC fix) | -9 data | 0 |
Step 1 (against master 0b8de83): cb.py code 65664 -> 65227 (-437), data 21421 -> 21412 (-9); link.log segs after
fixed-hole packing 64652 -> 64487 (-165; without the data drop 64693: the partition moved, 28 fixed code units against
31, and 261 bytes of fixed RAM left in pieces the packer could not fill; the drop packs this layout 206 better); gate
POISON=0 58807 -> 58831 (+24; 64_gB6A 48.4 -> 77.4 NOPs/iter by annotation, the rest of these files the same but for
the frame wait's attribution), live+POISON pass, farcheck 0 / --all 0.  Sessions IDENTICAL on the build before the data
drop: dd1 cs2 cr3 cr2 dj1 dm4 dm5 dm7 eq2 kc2 dn1.
Step 2: esgen's T - y0 = 0 fast path (LA_8843: (0x1A) = 0, (0x18) = x0 without the multiply and divide) gone: the
general path gives q = r = 0 and a clear carry into gba_sk0 on both sign paths, the same (0x18)/(0x1A) (-8 bytes, 0.003
edges/iter).  Merged master a152069 (logicB4 R7).  Against master a152069: cb.py code 65151 -> 64706 (-445), data 21421
-> 21412 (-9); link.log segs after fixed-hole packing 64022 -> 63483 (-539); gate POISON=0 58821 -> 58851 (+30), live+POISON
pass, farcheck 0 / --all 0; all 36 cov sessions and s00592 / s00633 IDENTICAL on the merged build (emu/cpca, own live masks).
About 30 of the role's 150 NOPs spent, at ~11 B/NOP.
Looked at and left (priced on this round's profile):
- the other fast paths in these files are speed caches whose general path costs far more at their frequency: PC_ROWS'
  hit and ztr (moved rows, 0.37/iter) against zcmiss's full build; the near records' inline clamps (zrq*, 1.03/iter)
  against zrf1's zkd/zku calls (-70 B, ~+60-130 NOPs); pm_isqrt's 8-bit path qzs (1.33/iter) against the 16-bit one
  (-51 B, ~+90 NOPs); rl_gen's i = 0 shortcut (now every line: the multiply and divide, ~+35 NOPs for -16 B); the zf6
  row fill as 8 pairs (-16 B, ~+10 NOPs); f_proj0 (BBC work done before the flip wait: moving it after costs the
  projection's time).  vzd0 (pc_circ's d = 0 case) is not the general path's result (PV_HX, PC_DNZ differ).
- esgen's negative-slope r = 0 case (ea = -q, eb = 0, against ~q / edy - r) steps the same x, but 60_frame's gzp_e8c
  reads ea/eb too (raster's file).
- f_lines' two loops (explosion bolt, enemy lasers) as one body with patched (IX+d): ~-15 B, but neither ran in the gate.
- r7_e16 / esgen's vertex fetches by a helper (~-5 B net), PF_HOOK's record copies by a table (~-12 B, ~+200 NOPs).
## Raster and frame files for size, round 8, 13 December 2026 (role raster R8, fresh eyes, on master 0b8de83)
Files: 20_raster 21_raster2 22_raster3 60_frame 61_frame2 62_frame3.  Angle: the frame's window store (round 5's (W)
finished: nothing reads &0A-&0D in or after the frame now), unrolls at low counts rolled where the price is >= 5 B/NOP,
cold code shrunk, zero-cost JP -> JR / jumps to the next piece, z80flow's dead instructions read by hand.  Census:
scratch cpce ZPF (frameZP's, extended with reads-before-write AFTER the window: every access to &06-&27 / &D2-&FC by
PC, in F_FRAME's window LB6_85C6 .. LB6_8649 or out of it) on 0b8de83's gate.
| change | cb.py code | NOPs/iter |
|---|---|---|
| master 0b8de83 | 65664 | 58807 |
| F_FRAME's window store (hzff5: LD HL,&FD02 : LD (&0A),HL : LD HL,&BF01 : LD (&0C),HL) gone: in the window nothing but those stores touches &0A-&0D (every frame reader reads the constants as immediates since R5-R7: discs, R_POLY, stars, text, r7_pf16, R_DISCROWS; F_PDOT / R_DOT / lines read none), and after it the game writes each byte before reading it (0 reads-before-write in 9990 windows; SC/SCH, P/Q are its scratch) | -12 | -16 |
| f_sight2's R_WR scan: the five unrolled 8-row groups (POP-read, ORed) as one DJNZ loop (B = 5); a group with a bit 7 enters fzsg_wh with HL = SP - 8 (was five LD HL,n / LD IY,ret entries) and comes back by JP fzswr (was JP (IY)); fzsg_wrd puts B = 0 back for LB6_9652 | -90 | ~+17 (0.83 scans/iter; 5.3 B/NOP) |
| r_wclear (R_DISCROWS' head, dsc): R_WR's rows cleared 16 a pass with two entries (B = ceil(m/2), m = rows/8, an odd m entering the second half) in place of 32 a pass with four (~76 rows/iter) | -60 | ~+6 |
| zrow1 (the disc layer's black repair of a row, cold): one rzs call for pixels L'..R' (exact in columns 0 and 63, whole bytes between: L AND &FC / R OR 3) in place of the two edge masks (zr1_eg) and the middle run; zr1_l / zr1_n gone; hole 5 (szyp+&C0) re-packed (szcae first: 4-aligned) | -83 | 0 |
| rz2_on (0.02/iter, 17 bytes, JP C only) into hole 5's freed room (its JR back as JP) | -17 | 0 |
| fzgk_y (f_glyph's clipped path: row 0 / edge columns, cold): the clip with the window's constants (row 0 from line 1, rows 1..23 whole), as the fast path already assumes | -16 | 0 |
| the stars' record store as a subroutine (stq_rec, rzsp_ic's tail) for rzsp_col (cold) | -9 | 0 |
| jumps to the next piece dropped (fzq_go -> LA_8466, _PCL's -> LA_851A, LB6_9026 -> LB6_9031, LB6_8469 -> LB6_84A4: fall-through, one unit); r_segw's JP cc,rzsg_last x4 and f_glyph's JP gzgu as JR (one piece) | -17 | ~-1 |
| z80flow dead, each read at its line: fzq_tt's exit DEC L / CP B, gzcol_hp's LD A,HIGH(LB6_BC21) (LB6_9249 loads A first); fpj0's LD DE,&14 -> LD E (D = 0 from the loop's LD DE,&9C) | -5 | 0 |
Totals: cb.py code 65664 -> 65357 (-307), data 21421 (same); link.log segs after fixed-hole packing 64652 -> 63810
(-842, layout helps); gate POISON=0 58807 -> 58802 (-5; the role's spend: sight +17, wclear +6 against the window's
-16), live+POISON pass, farcheck 0 / --all 0 at each step.
Merged with master a152069 (logicB4 R7): cb.py code 65151 (master) -> 64844 (-307), data 21421; segs after packing
64022 (master) -> 63686 (-336); gate POISON=0 58821 (master) -> 58823 (+2, layout), live+POISON pass, farcheck 0 /
--all 0; all 36 replayable cov sessions and s00592 / s00633 IDENTICAL on the merged build (own live masks).
Priced and left (under 5 B/NOP or not provable):
- fzsg_wh's 8 unrolled rows (with its patched re-entry) as a loop: ~50 bytes for ~+43 NOPs (11 rows/iter).
- r_wclear 8 rows a pass: ~25 bytes more for ~+20 NOPs.  The text overlay's two 8-row OR chains (LB6_9433, 1/iter):
  8 bytes each for +27 NOPs.  The stars' record store (12 bytes, ~13 copies) as PUSH HL / EXX / POP DE / LD (HL),E..:
  -4 bytes a copy, +3 NOPs a store (~1.2 B/NOP).
- szk's run through szw's (D = 0 by a pushed restore stub): ~+20 NOPs a strip (6.9/iter), <1 B/NOP.
- f_discspans' sun / planet set-ups (LB6_8915 / LB6_895B) as one: ~1 byte for the sun alone, 3.2 B/NOP both.
- H_CIRC's CNT from STP (E = A + 64): X, Y and A are its exit values (the 9B82 code reads them): +2 NOPs for 2 bytes.
- rzp_* / rzq_* (B5d 8507-8784, 678 bytes at 87 NOPs: the rarer two-colour rows, cold paths ~400 bytes) by tzdg's
  general repaint: not the same R_PR* / dirty-extent side effects (round 4's szr finding); left.
- label-relative redundant loads (LD HL,LB5_99xx with H equal by layout), 1 byte each: not taken.
- the frame's keep (7 words): &06 (frame-colour sites, left alone this round), &0F/&12/&1E/&20/&24/&26 as round 7 lists.
## Cold code R8: shared shapes, the logger clear by PUSH, sound indexing (role cold, round 8, 13 December 2026, on master 0b8de83)
Files: 70_cold 72_gM 10_platform.  Angles tried: cross-routine shapes (dupseq over the listing filtered to these files,
and a scan of the override text for repeated call shapes), a gate profile over all iterations (PROFCNT) to price
speed-for-size trades in 72_gM's flight-adjacent code, zreach, and z80flow's findings on a fresh build.
| change | cb.py code | RTX | gate NOPs/iter |
|---|---|---|---|
| qv/refund (B7c 92E9/933B): run only as the four laser items' JSR qv : LDA #type : JSR refund, now one routine entered with A = the type (PUSH AF over qv's menu, falling into refund with X = the view); refund's entry carry was qv's OR A (clear), now the site's (an equal CP or an XOR: clear) | -12 | | 0 |
| gmqgd (72_gM): the hooks' CALL gmqg : RET NZ : CALL zdrop (LM_28EF, 28FF, 290A, 291C, and H_PTCLS's with SCF after) as one plain call: NZ: POP HL : RET is the hook's RET NZ; Z: JP zdrop drops the hook's return address under gmqgd's own (zdrop sees the same stack and keeps AF) | -12 | | ~0 (0.02 calls/iter) |
| byte pairs as words: TT14/TT105's (0C35/0C36), (E1/E2) heads (LD HL,(nn) : SRL H; A and the carry as before where read: 88A1 reloads A, SUB sets the carry), DOENTRY's two system-coordinate compares | -6 | | 0 |
| MA's ISDK head (M 3179): the INWK+0/3/6 sign OR is TACTICS' gmtz (@C; the later LD L,&A1 becomes LD HL,&A1: H is not trusted after a call a layout could make far) | -6 | | 0 (0 in the gate) |
| zfill (10_platform, FILLKL, 1/iter): the logger clear (17 x LD (HL),A / INC L) by 8 PUSH HL with SP at &D4 plus LD (&C3),HL, inside the DI the fast pass already had (SPOK &C4-&D4; SP saved in the restoring LD SP's operand) | | -13 | -2 |
| zsn (sound, 0.43/iter): the two table indexes by ADD HL,DE (D = 0; the data byte kept in B, which zsn saves, instead of D) in place of ADD A,L / JR NC / INC H | | -7 | ~-1 |
Totals: cb.py code 65664 -> 65628 (-36), data 21421 (same); RTX (in segments, outside cb.py) -20; link.log segs after
packing 64652 -> 64369 (-283, mostly layout); runtime unchanged.  Gate POISON=0 58807 -> 58772 (-35, layout plus the
zfill/zsn cycles), live+POISON pass; farcheck 0 / --all 0.  No NOPs spent.
Merged with master a152069 (logicB4 R7): cb.py code 65151 -> 65115 (-36), data 21421 (same); segs after packing
64022 -> 63970 (-52); gate POISON=0 58821 -> 58792, live+POISON pass; farcheck 0 (407 far sites) / --all 0 (1220).
Sessions: all 36 replayable cov sessions and s00592 / s00629 IDENTICAL on the merged build (own live masks), and on the
pre-merge build too.
Priced and not taken:
- the 72_gM flight code the gate runs (TACTICS 0.1/iter, H_EE31's hook 0.24, BLINE 0.13, MA's tails 0.13) is already
  written for size; the shared helpers available there (LD E,n : LD HL,(INF) : ADD HL,DE : LD A,(HL) at 14 sites,
  gmtz-like OR chains, TACTICS' 16/19/1C sign OR twice) save 2-3 bytes a site for a CALL/RET (8 NOPs) each: 1-4 B/NOP.
- unrolled code in these files that runs every iteration (zfill's ten-line fast pass, zkline/zfill's PSG set-ups,
  zay's two strobes): rolling or sharing them costs 2-5 NOPs a byte saved.
- zreach: only rt.asm's gmto7s (SCF, 1 byte) is unreachable; LB4_BAD5 (JP zfill, 3 bytes) has no caller but carries
  callw.txt's FILLKL edge for the partitioner; both left.
- z80flow's remaining findings here are the known unsafe kinds (B/D zeroings, the FDC's INC C, H-already-holds loads
  after calls) or 1 byte (gmph22's LD C,L).

## Stock-6128 banking, implementation (docs/BANKING.md's steps; role bankimpl, 13-14 December 2026, on master 32778e9)

The plan in docs/BANKING.md, worked through in order, one commit a step.  Every step: POISON=0 and live+POISON gate
PASS, farcheck and farcheck --all 0 findings, all 36 sessions/cov sessions with a live.dead + s00592 s00629 s00633
(sessions/regress) IDENTICAL (replays of a frozen copy of the build, 6 at once: about 30-60 minutes under the
machine's load).

Step 1 (48c1c0c): cpce STOCK=1 models a stock 6128: the run stops (STOCK ...) on a RAM configuration with page bits
(the 512K expansion), on C2/C7 (C0 only at boot), on a code fetch from a screen bank at &4000 outside row 31, on a
fetch from bank 3 at &C000 (C4-C6), and on a loadmap block above 7.  segat(): the link segment at an address in the
configuration in force (512K: page bits at &C000; STOCK: segment k = bank 4+k at &4000 for k = 0-2, segment 3 = bank 7
at &C000); profile keys, hooks, lmap, CODEWRITE, WILD, NOPS use it.  Off by default: gate unchanged (58,853).

Step 2: the configuration byte.  &7FFF (the last byte of row 31 block 7) holds &C1 in bank 1 and &C3 in bank 3 (and
will hold &C4-&C6 in banks 4-6); SCR31's data may use 63 bytes.  zxs now holds the whole bank-7 configuration, &C1 or
&C3 (bit 1 = X), with &7F after it, so LD BC,(zxs) gives the gate-array port and that configuration (the stock
layout's bank-7 thunks).  The runtime reads the configuration in force from &7FFF: zh1r, zfw, zacc's X flip (kz2ax),
the interrupt's SOINT call (link_tail _zirqin: C' = the configuration, mapped back by OUT (C),C), zfarS/zfar_ret.  On the
512K layout the segment's page bits still come from zsid (&FFFF); rt.asm/zfar.asm have both forms under IF ZSTOCK
(link_tail emits ZSTOCK from link.py's STOCKL, 0 until step 6).  cpce CFGBYTE stops a run whose &7FFF does not name the
configuration in force (512K: its low bits; STOCK: all of it); CFGCHK=0 turns it off.  Gate 58,853 (no change).

Step 3: row-31 thunk copies for every bank that maps at &4000 (link_tail COPYB: 1, 3 on the 512K layout; 1, 3, 4, 5, 6
on the stock one), _tcfg(k,b) the configuration load in the copy in bank b: 512K a constant per copy (as before, the
same bytes), stock C4-C6 constants and LD BC,(zxs) for bank 7, so every copy is the same bytes (checked after
assembling: "row-31 thunk copies differ" is a link error).  r31 data and the configuration byte are copied the same
way.  zdrop's local-frame test also needs the low byte >= &C0 (banks 4-6 hold code in the same pages below row 31).
512K binaries unchanged except rt.bin (zdrop).  Gate 58,853.


Step 4 stopped (needs a decision; groundwork committed, off by default).  tools/scrw.py turns cpce SCRPC audits into
tools/scrw.txt (code label -> screen access; this one: the gate and all 39 replayed sessions on the step-3 build, 89
labels).  kzpart KZ4=1 partitions into the four banks (per-bank limits _kl/_sl/_flim, banks 4-6 less KZRES46 = 640 for
the row-31 holes; the Master's arrangement as the seed; pins: bank-1 access -> bank 7, bank-3-only -> banks 4-6;
KZPINV=n prints the pinned units of n bytes and up).  KZ4=0 (default) links exactly as before (binaries identical).
What it finds (KZ4=1: "NO ROOM kzpart"):
- Bank 7's pinned units are 26,514 bytes (kzpart's bound units: plain references, stack depth, loops):
  B5d disc window 9,063 (1,069 of it writes the screen; the rest the per-row compute bound to it), the meridian
  window B7 7,189 (gk_zone/gk_ztt, the planet's kept-row writer, 1,116 bytes, write bank 1: seen in the cov sessions,
  not in the gate or the six docked sessions of docs/BANKING.md's audit; LB7_B806 there makes ~15 calls/iter into the
  rest of the meridian code), B6 frame layer 5,206 (writers 1,949: the text map LB6_9433, stars fzsg_off, hangar
  gbf_nx, and LB6_AF5F 898 bytes run only docked), A 2,200 + 343, B5 2,190 (649 never run in the gate) and ~420 small.
- Split by hand to writers only for B6 and B7 (plain CALLs -> @C, the SMC/variable sharing between gz_mdk, fzsg_off,
  gbs_tbp, LB6_878C's LD (gbf_nx),BC resolved), bank 7 still holds 9,063 + 2,200 + 2,190 + ~670 + 1,949 + 1,116 =
  17,184 bytes against 16,384 (plus its G7_ thunk tables), and the meridian split costs ~15 crossings/iter (~400 NOPs).
  Moving B5's never-run 649 out leaves ~16.5K: still over.
- All banks: the 512K build's segments hold ~63.0K (seg*.bin without trailing zeros) against 64,000 (4 x 16K less
  3 x 512 of row-31 holes), before the extra crossings' thunks and the holes' fragmentation (pieces up to 2,301 bytes
  against 1,984-byte windows in banks 4-6).
Options (for the user; none taken):
  (a) bytes for bank 7: grind the rasteriser (B5d/B5/A) and the screen writers (B6 text map/stars/hangar, B7
      gk_zone/gk_ztt) by ~1K, then split B6 and B7 by hand as above (+~400 NOPs/iter for the meridian's crossings
      unless its callees go with gk_zone);
  (b) BANKING.md option (c): trade fixed RAM, moving fixed data read only by banks 4-6 into them and the never-run
      bank-7 code (B5 649 bytes, the docked-only writers LB6_AF5F 898 and gk_ztt 276: about 1.8K) into the room it frees
      (fixed code that writes bank 1 runs in C1/C3 only, so callers from banks 4-6 need a thunk);
  (c) the far-call thunks in fixed RAM instead of row 31 (no 64-byte holes in banks 4-6: +~1.5K for banks 4-6 and
      no fragmentation, at ~400 bytes of fixed RAM): does not help bank 7.
Steps 5-7 wait on this.

Step 4, option (b) and the splits (the user's decision: the grind's ~1K for the writers, and here the fixed-RAM trade
and the B6/meridian splits):
- Splits.  B6 (60_frame LB6_9368: CALL gz_mdy x2 and CALL NZ,fzt_row1 -> @C; 62_frame3 F_FRAME's CALL LB6_8837 -> @C)
  leaves bank 7 the text map, stars, hangar and briefing writers with what they share code variables with (2,587 bytes:
  LB6_9433, fzsg_off, gz_mdk, gbf_nx, LB6_AF5F, fzt_row1/rowp, LB6_878C, gbs_tbp, LM_237F).  The meridian: its kept-row
  writer LB7_B806 (31_planet2) was bound to the window by three bytes inside the window's code, PC_ROWS' cache keys
  pz_zcver/pz_zmvf (30_planet) and vzlast (32_planet3): now fixed data (63_data XDATA, no users), so the writer unit is
  1,482 bytes (gk_zone, gk_ztt, LB7_B605, qzt2, qzb).  kzpart (KZ4) ignores ASSERT lines (LM_2595's ASSERT named the
  writer's operands).  Crossings of the cut by tools/farw.txt: meridian 0.9 calls/iter (qzt2 goes with the writer;
  not the ~15/iter feared: LB7_B806's callees are its own unit), B6 2.1/iter: ~85 NOPs/iter together at ~28 a crossing.
- Bank 7 code in fixed RAM: tools/b7x.txt lists fall-through runs (their first labels) that stay segment 3's code for the
  link (calls in from bank 7 near, from banks 4-6 through zfN3 which maps bank 7; calls out through G3_ thunks) but
  link.py's _b7x places in fixed RAM (measured as _fixcode does, converted as segment 3 in link_tail's segment loop so
  their G3_ sites get thunks; fcode.txt for cpce's WILD).  Now: the five runs never executed in the gate (gbr_row/lay/put,
  gk_ztt, LB7_B605: 984 bytes).  Any bank-7 code may go there at no speed cost; the limit is fixed RAM.
- Fixed-code candidates (_fixcode's leaves) count 0 in the banks (kzpart _FCOK); KZ4 excludes bank-3-only writers and
  bank-1 writers named from outside bank 7.  KZ4 limits: KZLIM 16200, KZSEGLIM 16300, KZRES7 (bank 7's reserve).
- Where it stands (KZ4=1 with KZRES7=-2000, i.e. bank 7 allowed 18,200): bank 7's pinned code is 18,188 bytes, 17,204
  without the B7X runs, against 16,200; banks 4-6 then fill to 15.2-15.4K of 15,680 with their data and thunks, and the
  fixed data grows to 21,070 (more of it shared across banks than with six segments): 12,006 bytes named by fixed code or
  reached through zxl, 1,559 shared with bank 7, 2,710 bank 7's own (fixed because bank 7 is full), 2,158 shared among
  banks 4-6, 1,547 one bank 4-6's own (fixed because those banks are full), 1,090 unnamed.  The four banks' contents
  come to ~65.9K against ~63.4K: ~2.5K over in all, ~1.3K of it in bank 7.  The fixed-RAM trade cannot close this: the
  data that banks 4-6 alone use (3.7K) only moves the overflow into those banks.  KZ4=1 still NO ROOM; default KZ4=0.

## Regression: ships' face colours from a dropped light-vector default (14 December 2026, role regfix2, on master 32778e9)
The Commander Claude driver (frozen build 2791d1c61810 = master a152069) failed 17 continued-career sessions with SCREEN
differs, game state matching: s00775 s00785 s00786 s00787 s00789 s00801 s00802 s00806 s00811 s00815 s00819 s00823
s00824 s00825 s00828 s00829 s00830 (first divergence 9,356-16,922 iterations in, always some 20 iterations into a
fight).  They fail on 32778e9 too (s00811 at 9998, s00785 at 9433, s00819 at 11939: the later layouts move the first
differing pixel, not the fault).
Not a round 6-8 change.  Bisected over the driver's frozen builds (replays of s00811 with its live.dead): 2791d1c61810
(a152069), 8730088867a3 (~0b8de83), 223556d23462 (~ae00e1e), eb6d5201981c and e65b04e1f843 (af40386), 0d8076d10235,
37ee61eaae0c and ded2a7e8025c (11 December, the oldest kept) all differ at 9997 with the same hashes.  The earlier
sessions passed because none of them took the path below.
What differs (s00819 iter 11939, framebuffers dumped both sides, ADUMP): one pixel of a small ship at the screen centre,
red on the BBC, black on the CPC.  The last writer is R_POLY's one-byte span (BBC A 80BB, CPC zpb_s1) of the same face:
vertices identical (PCPEEK at A 81C8 / PCDUMP at gzp_f9), colour bytes R_COLE/O, R_COL2/3 different.  f_col's inputs:
same hue ramps, different levels (BBC 28 19 5 11 20 27, CPC 6 8 8 11 11 9), so L_REC's light differed.  L_SUN's
state, LV (LVL/LVH, B4 &BE44-&BE49: renderer state, never compared, and LLT, written each iteration before L_REC reads
it, so dead at every snapshot): at 11917 BBC LV = (&24F3, &24F3, &DB0D), the default; CPC LVL the same, LVH = &15 &FF
&00.  The first rotation (a full joystick roll, 11918) then made the vectors visibly different.
Cause: gD2 (ce8d7b0, 4 December, "unread BBC bytes dropped", 63_data.py) dropped lv_defh (B4 &BC19-&BC1B) as having no
label in use and no read in the gate or any cov session.  It is read: L_SUN's ls_r0 (54_b4y, LB4_BBE4) sets LV to the
fixed light by one LDIR of 6 bytes from LB4_BC16 (lv_defl, 3 bytes) -- lv_defh is the second half of that copy, read
through lv_defl's label.  ls_r0 runs only when LV is not set up (lv_ok bit 7 clear: ls_fix ran, i.e. slot 1 was empty
in a space view) and slot 1 then holds neither the sun nor the station with the sun parked.  In s00819: witchspace
(a Thargon, type 30, in slot 1), every ship killed (slot 1 empty from 10877: ls_fix), then a new arrival in slot 1 at
11876: ls_r0.  No gate or cov iteration does that, and the long careers with military lasers and Thargoid fights do.
With the bytes dropped LVH took whatever the link put after lv_defl (&15 &FF &00 on 32778e9), and every ship's face
levels were wrong until the next reseed from the sun (never, in witchspace).
Why the argument was wrong: "no use of any label inside" looked for labels on the dropped bytes, but a block read
(LDIR, a counted loop, label+k) reaches bytes past its label's own item; and "no read in the gate or any cov session"
proves nothing for a path those runs never take.  The census was right about what it saw and blind to the rest.
Fix (63_data.py): lv_defh not dropped; refs B4 &BC19 and XASSERT('LB4_BC19==LB4_BC16+3') keep the 6 bytes one block
whatever the layout.  cb.py code 64363 (unchanged), data +3 (21415); gate POISON=0 58853, live+POISON pass,
farcheck 0 / --all 0.
Verified (14 December, after the disk was freed): complete replays of all 17 sessions on the driver's frozen a152069
build (unfixed) differ at exactly the driver's iterations (9356-16922), so the failures are real, not truncated
outputs; on this build all 17 are IDENTICAL through their full length (16000-24000 iterations), as are all 36
replayable cov sessions and s00592 / s00629 / s00633 (own live masks).
- Checks of step 4b merged with master 01f8958 (KZ4=0, the 512K build: the splits relayout it): gate POISON=0 58,829
  (-24), live+POISON pass, farcheck 0 / --all 0, 36 cov + s00592 s00629 s00633 IDENTICAL.

## Cold code R9: DOSCLI's copy gone, the entry flags TT27 and DETOK never read (role cold, round 9, 21 December 2026, on master 607d286)
Files: 11_disc 70_cold, and tools/link.py (one line: the RT chunk zcmd).  Target: bytes in banks 4-6 (KZ4) and fixed RAM.
Earlier rounds left the cold UI at ~1.0-1.3 Z80 bytes per 6502 byte (scratch ovsz.py over the listing); a gate PROFCNT
run shows 72_gM's never-run code (docking computer, STARS2/6, ISDK, TACTICS' rare paths, ~2.3K) is as tight as the
cold screens.  Two structural leads paid:
| change | cb.py | fixed RAM | gate |
|---|---|---|---|
| master 607d286 | code 64362 data 21418 | free after packing 513 | 58829 |
| DOSCLI copied its command (CAT/DELETE/SAVE/LOAD, B7c 97A6-97F5) into link.py's 80-byte RT chunk zcmd for zdos.  The four strings are now fixed data themselves (an XDATA word zdcmds = LB7c_97A6, an address stored as data, makes link.py and kzpart fix the chunk; XASSERT keeps its four labels one block) and zdos takes the address in DE (DOSCLI: LD D,E : LD E,C; thunks pass DE), keeps it on the stack over the motor/seek/read, and keeps the command letter in zcmdl.  zcmd and DOSCLI's copy loop gone | code -13, data -78 | +78 free | 58829 |
| zdnf's jump to NEWBRK is a plain JP: NEWBRK prints "File not found" from (&FD) = zdnfm, an RTX label, with its own segment mapped; with @J they shared a segment only by the layout's luck (a latent bug of the kind farcheck cannot see: an address stored to memory) | 0 | | |
| TT27 (B4 9747 and its entries 9742/973C/963B/9637, 70_cold's 8730/8733/8740/8F0D/czp2/92BC) reads no entry flag for A >= 10: its first EX AF,AF' parks them and CP 10 sets its own; every A >= 10 path (ex, QQ16, the plain characters) sets the carry before any reader.  DETOK (B7c 8124) hands its entry flags to its exit only for an empty token (AF' at DTEX); TKN1's empty tokens are 4, 25, 111-114, 198, 199, 214 (RUTOK has none), and DETOK2's MT calls get SRL's carry.  So carry keeps before such calls with A a constant >= 10 (a non-empty token for DETOK) are dead: STATUS's flag tests (INC A : DEC A -> OR A, EX AF,AF' round ADD HL, CP &32 : CCF, CP 117 : CCF), refund's EX AF,AF' and INC A : DEC A (no et* site reads its exit carry), TT25/TT210/TT219/DETOK2/DOENTRY/SVE/BRIEF SCFs and CCFs, EQSHP/qv's CP : CCF before B4 8CB3 (starts XOR A), PDESC's second RUGAL load (kept in C) | code -35 | | |
Totals: cb.py code 64362 -> 64314 (-48), data 21418 -> 21340 (-78); fixed RAM +78 free; gate POISON=0 58829 (0 NOPs
spent), live+POISON pass; farcheck 0 (456 far sites) / --all 0 (1219).  KZ4 (KZRES7=-2000): banks 4-6 with data and thunks
15343/15586/15567 -> 15408/14761/15678, bank 7 18307 -> 18299, fixed data 19721 -> 20322: the partition moved data
between banks and fixed RAM, so per bank the change is lost in its noise; banks 4-7 + fixed 84524 -> 84468 (-56).
Sessions: all 36 replayable cov sessions and s00592 s00629 s00811 IDENTICAL on this build (frozen copy, own live masks,
each with its live-mode line).  The disc path: sc1, sv1, sv2, pc1 replayed again with PROFCNT: zdos ran 11 times
(SAVE 7, LOAD 4; zname/zfind each time), all IDENTICAL.  CAT, DELETE and "File not found" (zcat, zdnew, zdnf) are run
by no session; their changes are zdos's shared head (command from DE) and zdnf's plain JP.
Priced and left (leads for other owners):
- the same TT27/DETOK fact holds in 57_gB4*/45_hot callers (logicB4's files): SCF/CCF/INC-DEC carry keeps before a TT27
  with a constant A >= 10 are dead.  Not before NOISE (LM_29C3 returns at once with the entry carry when sound is off)
  or pr2/TT11/TT26/pr5 (read it).
- row 31 of the screen banks, blocks 0-6: on the stock layout each bank keeps whole 64-byte blocks for the thunk copies
  (KZRES46), but zret/zfN use 32 of each block's 64 and the zc thunks fill blocks 2-6 only as ZDP/ZCP need.  Read-only
  data copied there (as SCR31 does for block 7) costs nothing in banks 4-6: DETOK's zhx (70) and ex's zqx (37) would
  leave the banks.  A link_tail change (link owner's).
- nouser fixed bytes M 2F54-2F55 (hdA, stackpt), M 2683 (gA), M 3C7D-3C7F (fkn, fki, fkrb): 6 bytes, a 63_data DROP each.
- NOISE's table lookups by IX/IY (~12 bytes): every caller's IX/IY would have to be dead after it (not checked).
- Huffman text (bank 1's hole, 3583 of 3584): an order-0 optimum is 3391 bytes and pair merging (BPE) gains under 5%:
  the tokens already carry the text's structure.



## Bank-7 writer code shrunk and split from its logic (role wr9, 14 December 2026, on master eaee1f6)
Goal (docs/BANKING.md step 4, NOTES above): less code that must sit in bank 7 beside the back buffer.  Measures, from a
KZ4=1 link with a scratch dump of kzpart's pinned units (tools/scrw.txt's bank-1 labels): M1 = kzpart's "KZ4 pins: bank 7"
(whole bound units); M2 = the step-4 hand-split view (raster units B5d/B5/A whole, other maps only the link pieces that
hold a bank-1 label).  Before: M1 26,514, M2 16,337 (the step-4 estimate's 17.2K less unit 10's B5d head and SMC sharing).
| change | M1 | M2 | gate POISON=0 |
|---|---|---|---|
| master eaee1f6 | 26,514 | 16,337 | 58,853 |
| szqx one page, no szyp (22_raster3 _wr9_szq): szw's row-base operand is the real zrl/zrh base, the strip's first byte HIGH(szqx)[x] OR the base's low byte (+2 NOPs a strip, ~98/iter); the row-base loads read zrl directly (-1 NOP, ~55/iter); the szwx/szkx tails OR (HL) (+1).  -768 (szqx pages 1-3) -192 (szyp); hole 5's blocks follow szcol as plain code | 25,555 | 15,378 | 59,017 (+164; 5.8 B/NOP) |
| R_FLARE (66_gB6S): its two back-buffer accesses in one piece, gbs_rd (a probe: LD A,(DE), @C) + gbs_wr (a row's span ORed in, @J from gbs_row1); the rest (~830 bytes) has no screen access | | | |
| f_glyph (60_frame): the font-to-screen loop gzgw is its own piece, @J with BC = screen, DE = font, IXL = lines, IXH = mask (fzv_gm, was fzgm_m's patched AND); the text map (~630 bytes) leaves | | | |
| k_settle (57_gB4c): its screen read gk_rd (LD A,(BC)) moved into gk_zone's piece, @C; gk_ztt/gk_settle/gk_full and the meridian unit (7.2K) are unpinned | 18,960 | 13,663 | 59,010 (-7) |
| zsw_px after stw_cnew's JP (22_raster3): the stars text ended in a 7-byte routine, under PIECEMIN, so R_DISC2 (65_gB6B5, cold, ~940 bytes, no screen access of its own) fell into the stars unit | 17,959 | 12,662 | |
| R_POLY (20_raster): phase A (edges, clipping, LA_81C8..LA_8D98, ~2K) reaches phase B by @J zpb_in (edge pointers in BC/DE; zpb_in moves them to BC'/DE' and fills zpbt itself); OA_8122/OA_8125 live with phase A | | | |
| f_sight2 (60_frame): the vertical arms (hzvarm, the sight's own writes) are the piece fzsg_arm, @J with C = mask; fzsg_spn moved up so nothing plain-references it | 15,971 | 10,464 | 58,992 |
Totals: M1 26,514 -> 15,971 (-10,543), M2 16,337 -> 10,464 (-5,873); real bytes removed (code + tables) ~980 (link
"code bytes" and the szqx/szyp pages); gate POISON=0 58,853 -> 58,992 (+139 of the 300 allowed).
For the banking agent (link side): the splits are @C/@J sites, so on the stock layout they are far: per iteration about
0.34 phase-A -> phase-B jumps (polygons), 0.47 glyphs, 0.12 sight redraws (~50 far crossings' worth of NOPs);
R_FLARE / k_settle are 0 in the gate.  tools/scrw.txt was edited by hand for the renamed access labels (gbs_v2 ->
gbs_rd, gbs_dr -> gbs_wr, gk_v0 -> gk_rd); the other labels' instructions did not move.  Data the logic shares with
a writer piece still binds units where a plain reference remains (gk_zone carries the k_ words gc_kta..gc_kdr that
k_pre/k_settle read: that is why its piece shows 105 bytes; the k_ words could go to fixed RAM).
Left: unit 108 (the disc window, 8.1K) holds cold two-colour row paths (rzp/rzq/rze ~500 bytes, 0 in the gate),
r7_crep (LB5d_8C3F/8D06, 437 bytes, 0.06/iter) and B5 bits bound by plain CALLs; making those @C and giving them
register-only interfaces would take another ~1K out of bank 7.  The stars unit (1.2K) is hot and unrolled.
After merging master 607d286 (bankimpl step 4b: B6/meridian splits, tools/b7x.txt), with the step-4b measure (KZ4=1):
- KZRES7=-2000 (bank 7 allowed 18,200): pins 18,188 (master; 17,204 without the B7X runs) -> 13,326 here (no B7X run
  is pinned any more: gk_ztt/LB7_B605 hold no screen access, gbr_* left the stars unit); bank 7's placed code
  17,572 -> 16,794 (the partitioner fills the room with unpinned raster code).
- KZ4=1 at the default limits now LINKS (it was NO ROOM): banks 4-7 code [15048, 14996, 15093, 15754] of 15,129 x 3 /
  15,769 (kzpart's retry with KZLIM 15769), segs after packing [15213, 15164, 15300, 15995], runtime KZFRES 89, elite.lst
  0 errors.  Only the link was checked (STOCK=1 runs need steps 5-7); the margins are small (bank 4 +81 bytes of data
  room), so the other roles' grind in banks 4-6 still matters.
Checks on the merge with 607d286: gate POISON=0 58,999 (master 58,829: +170), live+POISON pass, farcheck 0 / --all 0,
all 36 cov sessions and s00592 / s00629 / s00633 IDENTICAL (emu/cpca, own live masks, each with its live-mode line).

## Flight logic, ship AI, lighting, dials and B4 for size, round 9 (role logicB4, 14-21 December 2026, on master 607d286)
Files as rounds 3-8.  Target: what lands in banks 4-6 (KZ4=1).  Angle: repeated parametrised structure in cold code
(the DIALS bars), never-read stores (the BBC source's own "never used" notes), and peepholes the earlier scans missed.
| change | cb.py bytes | NOPs/iter |
|---|---|---|
| DIALS (51_b4dials): a bar whose source changed (~0.13/iter) is handed to czbar by one CALL and the data after it (SC's high nibble + shifts + kind; then t, b by kind); czbar writes the gr<i> CP-operand cache 6 bytes before its return address (asserted per site), sets SC / &CC0 / &CBE / &CBF and calls bzqdil, which makes the clamp, colour and length tests itself (the g4s_dj length JRs, their 9 g4s_tab entries, czdl6/czdlK/czdlE1/czcl33 gone) | -165 | ~+5 |
| DIALS: the energy banks (&CC4, &CC3, &CC2 = 32 each while it lasts, the rest to bar 11) by a 3-step loop; &CC1 (never read) not stored | -37 | 0 |
| DIALS: bzqdil and bzqdil2 share the span code (k = 3 / 5 in B; a changed colour or an unset &FF cache is the full span through the same code: C = 0, A = 32 - k) and fall into bzqdseg (no CALL/RET); &CB1 / &CAF / the colour are written before the length compare (workspace only bzqdseg reads) | -56 | ~-3 |
| DOEXP: frump (&CA6) not stored: no code reads it (BBC source: "never actually used"; not in the commander file) | -3 | 0 |
| TT66: COL / &11 by one LD HL,&FF0B : LD (&10),HL | -4 | 0 |
| PIXEL2: JP LB4_894E -> JR (the next override, bound by fall-through) | -1 | 0 |
Totals against master 607d286: cb.py code 64362 -> 64096 (-266), data 21418 (same).  KZ4=1 (KZRES7=-2000) link: banks 4-6
segs 16013 + 15458 + 15658 = 47129 -> 15658 + 15270 + 15739 = 46667 (-462), fixed data 20820 -> 21066 (+246, the
partition moves private data), bank 7 19071 -> 19021; all four banks + fixed 87020 -> 86754 (-266).  kzpart's
estimate with data and thunks: [15343, 15586, 15567, 18307] -> [14746, 15528, 15428, 18312].  Gate POISON=0 58829 ->
58831 (+2), live+POISON pass, farcheck 0 / --all 0; all 36 replayable cov sessions and regress s00592 s00811 s00819
IDENTICAL through their full length on the final build (own live masks).
Debugging note: czbar1 (bar 11's entry, no cache write) first lacked the POP of its data pointer: WILD at iteration 1
(a RET into the runtime); replays of that build also stopped at iteration 1 yet printed "IDENTICAL through 1
iterations" -- check each replay's iteration count against its events, not only the verdict word.
Priced and left: SPS2's 64-byte quotient table as (13 n) >> 6 (exact for n < 64; 12 bytes, +17 NOPs a call, 2 calls/iter:
1.7 B/NOP); the compass dot table (32 bytes) as 8 masks AND a per-row colour pattern (&FF, or &5F / &AF by row parity:
exact) saves ~14 bytes net but changes C at CPIX's exit, which the compass cache keeps; TIDY's two NORM copy-in/out
blocks as one routine (3.4 B/NOP); LL48's nine log patches (~2 B/NOP); the M% key tests' carry-keeping AND (_nzand,
3 copies) as a helper (~5 bytes).  The cold code in these files has now had four peephole/census rounds; the static
scans this round (adjacent byte-pair stores, stores with no reader anywhere, JP -> JR, 3+-fold repeated shapes) found
only the items above.
Second pass (same role, on master b604648, merged with 3075ec3):
- Replays of master b604648 (frozen copy, own live masks): all 36 replayable cov sessions and s00592 s00629 s00633
  IDENTICAL, each with its live-mode line and its end iteration equal to its event count (6000-24000).
- Six whole fixed chunks that no code names (link.log "nouser") dropped in 63_data: hdA/stackpt (M 2F54), gA (2683),
  fkn/fki/fkrb (3C7D), exlook/coltabl (B4 9992), cpox..cpsc (9AF9, COMPAS's old-dot cache: the native COMPAS XORs),
  buf (A7AC, KTRAN's head); each is its own chunk (placed apart by the link), so no block read from a neighbouring
  label can reach it, and their regions are in no snapshot.  cb.py data 21340 -> 21319 (-21, fixed RAM).  Gate POISON=0
  59043 on the merge with 3075ec3 (59010 on b604648 + the drops), live+POISON pass, farcheck 0 / --all 0.
- KZ4=1 (default limits) on the merge: banks 4-7 with data and thunks [15539, 15680, 15248, 16019], fixed data 21279,
  runtime at its limit after two KZFRES retries (the partition's noise: master's [15617, 15373, 15479] has the same sum).
- Leads checked and left: the TT27/DETOK carry fact finds nothing in 57_gB4*/45_hot (their SCFs before those calls feed
  pr2/TT11's decimal point).  Row 31: on the stock layout blocks 0/1 have 32 bytes free each (4 x 8 used) and the zc
  thunks fill blocks 2-6 three at a time (12 ZDP now: block 6 free), so zhx (70, one sequential table) fits nowhere and
  zqx (37) only while ZDP <= 12: not without packing the thunks differently (link_tail).  NOISE by IX/IY: z80flow has
  IX and IY live after every NOISE call (conservative: unknown callees), so not provable cheaply.
- Sessions on the merged build (8be2c0a): all 36 replayable cov sessions and s00592 s00629 s00633 IDENTICAL, each with
  its live-mode line and its end iteration equal to its event count.
- Merged with master d148a02 (shipsB6 R9): gate POISON=0 59047 (master 59042), live+POISON pass, farcheck 0 / --all 0,
  39 sessions IDENTICAL through their full length (live-mode lines, end iteration = event count).


## Stock 6128: steps 5-6 done, the build runs as a stock 6128 (role bankimpl, 21 December 2026, on master 3075ec3)
The default build is now the stock layout (link.py/gate.sh STOCKL=1; STOCKL=0 links the 512K layout, still passing:
gate POISON=0 59,034 = master, live+POISON pass).  Segments 0-2 = banks 4-6 at &4000 (C4-C6), segment 3 = bank 7 at
&C000 (C1/C3); cpce runs a stock build as a stock 6128 (build/out/stock.txt).  HACKING.md "Memory map" has the rules.
- Step 5, bank-3 writers through &C000: in the units the screen audit pins to banks 4-6, the screen address gets +&8000:
  57_gB4c HLOIN rows, PIXEL (gc_px1), bulbs (gc_bl1): '@S3' after the zrh row lookup; the missile blocks (H = &4F,
  loop end &77: ZS3H on both); CLYNS's edge bytes (ZS3A); 51_b4dials bzqcpd and 50_b4 bzcpc (SCAN/DIALS' BBC->CPC
  conversion: &38+ZS3H); 54_b4y dzLxy (LOIN, the docked lines: OR &40+ZS3H; dzLst's row steps work modulo the window);
  40_logic zes (the dashboard text-row clear: &40+ZS3H); 10_platform's CLYNS clear (H = &45+ZS3H).  zxl adds &80 in
  C4-C6 (CHPR's glyph writer and the compiled ones), zacc only records X there.  kzpart pins every unit with @S3/ZS3 to
  banks 4-6 (never fixed code, never bank 7).
- Step 6, the relink: link_tail _stkpack packs banks 4-6 into the eight windows around the row-31 holes (first pass in
  order and measured, then placed best fit with those sizes; a run longer than a window is split with a JP; up to six
  passes for JR/size changes).  Configuration loads for the stock layout (_cfgA: C4-C6 constants, (zxs) for bank 7) in
  the interrupt's SOINT call, zw/zfarS thunks, @ACC (no OUT in banks 4-6), zfw (zfws = C4-C6 or 0 for bank 7).
  z80flow/farcheck/tr.py know the paged windows (model.segwin/inseg/skey; build/out/b7xr.txt: segment 3's code in fixed
  RAM).  cpce BANKW=file: writes into banks 4-6 by writer (stock).
- Found on the way: k_setbuf7 (72_gM LM_25A7) kept HL across a cross-segment SMC store (LD HL,t : CALL zw.. loses it),
  bound to k_pre only by an ASSERT line before; under the four-bank partition the kept-row extents went to WP (cr2, cr3,
  dd1 differed).  Fixed (HL afresh) and link.py now fails with ZWHL on that pattern.
- Fill (stock link): banks 4/5/6 free 585/509/858 bytes in their windows (seg0-2.bin 15,781/15,821/15,489 to the last
  window); bank 7 15,384 of 16,384 (1,000 free); B7X 992 bytes of bank 7 code in fixed RAM; runtime 39 bytes free.
- Cost: gate POISON=0 59,232 NOPs/iter (512K layout 59,034: +198; the plan estimated +110 to +150), under 60,300.
- Checks (stock): gate POISON=0 and live+POISON pass, farcheck 0 / --all 0, 36 cov + s00592 s00629 s00633 IDENTICAL.

## Ships, frame layer and planet files for size, round 9, 14 December 2026 (role shipsB6, non-writer code, on master 607d286)
Files: 64_gB6A 65_gB6B5 66_gB6S 67_gB6F 63_data 30_planet 31_planet2 32_planet3, the non-writer code only (the writers
of tools/scrw.txt and what the bank split keeps with them in bank 7 were the writer grind's).  Base: cb.py code 64362 +
data 21418; KZ4=1 KZRES7=-2000 link: segs [16013, 15458, 15658, 19071], fixed data 20820; gate POISON=0 58829.
Where my files land in the KZ4 link (code bytes by output file, the base): 30_planet 3764 and 32_planet3 1364 (bank 5),
31_planet2 152 (pm_isqrt, bank 5) + 842 (PF_HOOK, pf_tilt: bank 7 only because KZRES7=-2000 lets kzpart fill bank 7;
they are not pinned), 67_gB6F ~2.2K (bank 6) + fixed, 66_gB6S ~1.5K across banks 4-6 (f_slot, F_PDOT, F_DSTAR, f_winding,
the hangar), 64_gB6A and 65_gB6B5 bank 7 / fixed (the writer grind's).
| change | cb.py code | NOPs/iter |
|---|---|---|
| f_ship's and f_proj0's identical heads (slot -> C, IX, type E, F_SX4, the FC_MINVIS compare) as one subroutine gbf_sh (67_gB6F; the plain CALL binds 8FC7 and 9857 into one unit, as kzpart had them) | -11 | ~+2 (0.24 calls/iter) |
| f_ship's last XOR A before fsh_face (60_frame's 9026/9031 loads A at once: dead) | -1 | 0 |
| f_direct0's two 21-byte clears (&0FD0 R_SS, &1DC0 F_DSS) as one loop called once and fallen into (its tail A = 0, C = &FF runs twice) | -4 | 0 (cold) |
| F_GUN: A + A/2 with the original in L (not LD HL,&8A : ADD A,(HL)); V = XX0 + 20 by LD E,20 : ADD HL,DE with Y parked in A (not PUSH/POP DE), the exit's LD A,E gone (A = Y already) | -4 | 0 (cold) |
Step 1 (g1): cb.py code 64362 -> 64344 (-18), data 21418 (same); KZ4 link segs [15973, 15458, 15642, 19012], fixed data
20917 (the four banks + fixed data 87020 -> 87002: the partition moves bytes between banks and fixed data, the sum is the
code saved); gate POISON=0 58833 (+4, layout), live+POISON pass, farcheck 0 / --all 0; all 36 sessions/cov with a live.dead
and s00592 / s00811 / s00819 IDENTICAL through their full length (emu/cpca on a frozen copy of the build, own live masks).
Looked at and left (this round's prices; the hot planet code runs 1-9 times an iteration, so a CALL or a loop in place of
an inline copy costs 1-10 NOPs/iter for every ~5-15 bytes):
- PC_ROWS' two row-side copies (333 bytes each, rows in C / B, exits zkU / zkE) as one: by CALL/RET ~1.8 B/NOP; by swapping
  B and C around the up side with the exit telling the sides apart by B < C, +~16 NOPs a row (~17 rows/iter) and k = 0
  ambiguous: no.
- vzflush's 24 LDI as LDIR (-43 B, +24 NOPs, 0.94/iter) or LDI x8 loops (-26 B, +11): 1.8-2.4 B/NOP.  pct1's two unrolled
  thresholds as a loop (~-55 B, ~+40 NOPs).  zfnorm / zfnormv share all but their last branch (~-17 B), but only by a
  test per call (6/iter) or by sending zfnormv's zero numerator through zfdz (changes zfas's pzv_vs and the exit registers).
  ztr's four window tests by a ztlc+ztrc helper (-8 B, ~+7 NOPs).
- Ship blueprint edges (the solid build reads no edge list): the upstream blueprints already have none (each faces offset
  equals its edges offset), so nothing to drop.  F_HW/F_HW2, F_TM, F_SR, F_RP: all read (the disc rows, f_enter's border
  copy, the text map, the face levels, F_FRAME's record copy of &9C-&A4 and &24-&37).
- f_lines' two loops as one body (cold, never in the gate): patching three (IX+d) displacements and the base costs about
  what it saves.
- Merged with master b604648 (cold R9, wr9, logicB4 R9): cb.py code 63134 (master) -> 63116 (-18), data 21340 (same); KZ4=1
  (default limits, links now) segs [16556, 15177, 15749, 17148] fixed data 21085 (master) -> [16422, 15377, 15657, 17201]
  fixed data 21040: banks 4-6 47482 -> 47456 (-26), bank 7 +53, fixed data -45, all -18.  Gate POISON=0 59008 (master's wr9
  merge 58999), live+POISON pass, farcheck 0 / --all 0; 36 cov + s00592 s00811 s00819 IDENTICAL on the merged build.
- Merged again with master 3075ec3 (dropaud: F_FRAME keeps K3/K4 again): cb.py code 63150 (master) -> 63132 (-18); KZ4=1 the
  same partition as master's, segs [16556, 15177, 15765, 17148] -> [16556, 15177, 15747, 17148] (bank 6 -18), fixed data 21085
  both.  Gate POISON=0 59042, live+POISON pass, farcheck 0 / --all 0; 36 cov + s00592 s00811 s00819 IDENTICAL.
- Merged with master d148a02 (shipsB6 R9): stock gate POISON=0 59,236 (512K 59,042: +194), live+POISON pass, farcheck
  0 / --all 0, 36 cov + s00592 s00629 s00633 IDENTICAL (stock).  Free: banks 4/5/6 585/509/874, bank 7 1,000.
- Step 7 (measured above; open): SOINT is still in a segment (the interrupt maps its bank, as on the 512K layout); the
  +194 NOPs/iter is the four-bank partition's crossings (kzpart cut ~14 calls/iter vs ~8) and the bank-7 thunks' LD BC,(zxs).

## Stock 6128 step 7: the crossings won back (role bankimpl, 21 December 2026, on master e96e9c1)
Profile of the far crossings per flight iteration (PROFFLIGHT=1 PROFCNT at every thunk entry; scratch xings.py): stock
13.93 against the 512K layout's 7.58.  The largest extra: 1.92/iter of zw2_3, R_SETBUF (LB5d_8150, B5d: the Master's
bank-5 rasteriser) left in bank 6 patching the rasteriser's operands in bank 7 through the cross-bank store thunk; then
bank 7 <-> bank 6 calls (LB6_8DC1, LB6_886D) and the frame layer's calls into bank 7 (LB5d_8242, zpb_in).  Cause: kzpart
counted bank 7 as full (16,305 of 16,320 with data and thunks) though the link leaves ~900 bytes free there (bank 7's
private data goes to fixed holes after the partition: _dataspill).  KZRES7 now defaults to -900 (bank 7 may hold that
much more by kzpart's count): R_SETBUF and its fellows go back to bank 7 with the rasteriser, as on the Master.
- Crossings 13.93 -> 8.91/iter; gate POISON=0 59,266 -> 59,081 (512K layout 59,049); bank 7 16,262 of 16,384 (122 free),
  banks 4/5/6 free 554/323/1,776 (were 589/292/819: 2,653 in all against 1,700).  KZRES7=-700 gave a worse local optimum
  (14.6 crossings, 59,221): the partition search is not smooth in it.
- SOINT stays in its bank: the interrupt reaches it 0.10 times an iteration (2 NOPs/iter for the map/unmap); no fixed RAM.
- The playable disc rebuilt (mkdsk.py --game, TMPDIR in the scratchpad): BOOT=1 reaches the entry with the 55-byte loader
  tail different (as before) and the live+POISON gate passes from that boot (59,081).
- Checks: gate POISON=0 59,081 and live+POISON pass, farcheck 0 / --all 0, 36 cov + s00592 s00629 s00633 IDENTICAL.

## Speed towards the back-ported Master (role parity, 22 December 2026, on master d293e69)
Target: the Master after its back-port, 110,717 cycles/iter = 55,358 NOPs/iter; start 59,081 (stock layout), 3,723 over.
Method: flight-only PROF/PROFCNT (PROFFLIGHT=1), every listing line annotated with NOPs/iter and executions/iter
(scratch ann.py: per (segment, pc), labels and @ovr ranges), and the Master tip's own profile
(elite_master_bp build_bp/runs/p_s11/profile.json, by listing label, cycles / 2) set beside it.
Where the 3.7K is (CPC NOPs against Master cycles / 2, by area; overrides anchor several routines, so by region):
| area | CPC | Master / 2 | |
|---|---|---|---|
| stardust (STARS..KILL1) | ~6,900 | 5,560 | +1.4K: 345 IX/IY instructions an iteration (1,530 NOPs): six arrays 21 bytes apart, 5 NOPs an access against the 6502's 2 (abs,Y) |
| disc layer (r_dmb.. with the strip writers) | ~18.5K | ~17.4K | +1.1K |
| circle engine (pc_circ..pf_tilt) | ~11.1K | 12.7K | -1.6K |
| star plot and erase | 1,740 | 2,040 | -0.3K |
| frame layer less the flip wait | ~3,760 | ~2,830 | +0.9K |
| game logic and maths (bank 4, main RAM less stardust) | ~13.7K | ~12.7K | +1.0K |
| interrupts | 830 | 244 | +0.6K: six a frame (17.7 an iteration), the CRTC split's eight register writes a frame |
| far calls (8.9 crossings) | ~250 | (tramp) | +0.2K |
| the flip wait (ff2 / gbf_f2) | 556 | 787 | the 25 Hz cap (GVLAST): an iteration under 40 ms waits; not compute |
No one routine carries the gap: it is 5-10% on nearly every area, and the Master's back-port has nothing the port
lacks (every commit of ac16ec3..cpc-backport checked against docs/MASTER_BACKPORT.md's CPC commits; G9 ZEKTRAN is
here as 57_gB4c's unrolled stores, G18 is the BBC's ADC).  Hot compiled code is gone (134 NOPs/iter outside overrides);
5,009 NOPs/iter are spent in IX/IY instructions (1,300 executions).
Done:
| change | NOPs/iter (gate POISON=0) | bytes |
|---|---|---|
| MALC (40_logic zm1_ng): TYPE < 0 takes its own entry; the sun (slot 1, TYPE bit 0), outside TIDY's iteration and with byte 31's bits 7/5 clear, copies bytes 0-9 and 26-36 only (5 + 5 POP pairs and one LD SP): its vectors are read by TIDY alone, and MALW copies back 0-8 on exactly those iterations | 59,081 -> 59,041 (counted 39) | bank 4 +66; REVERTED (below) |
| vsync interrupt (rt.asm kzhv9): R12 (the next view's start) written after the flip bookkeeping, from the front buffer just decided, with A already holding zaccv | 59,041 -> 59,036 (counted 12) | runtime -3 |
The second is also a display fix: written first, R12 showed the old front for one more frame after the vsync that
releases the frame layer's wait, so the picture was 20 ms late and, when a light iteration was waiting on the flip, the
buffer being redrawn stayed on screen for a frame.  cpce SHOTMS at 48 consecutive vsyncs (120.00-120.94 s of the gate):
the same pictures, every view change one vsync earlier (dashboard rows change on their own, as before).
Tried and dropped (measured):
- Grind5's szqx pages 1-3 and szyp back in bank 7 (wr9 took them out: 960 bytes for +164): pins grow by 960, kzpart sends
  ~830 bytes of unpinned bank 7 code to banks 5/6 (free 612/253/865, bank 7 66): gate 59,049 against 59,036.  The
  tables' -164 is the evicted code's crossings: a byte of bank 7 is worth ~0.2 NOPs/iter either way.  They pay only if
  bank-7-visible bytes are found at no crossing cost: the cold pinned row paths wr9 lists (rzp/rzq/rze ~500 bytes,
  r7_crep 437, 0-0.06/iter) out by @C, or fixed data with one segment's users moved into that segment (KZDATA=1: LX_0500,
  the stardust's XS/YS pages, 512 bytes, and B6 &A804, f_col's ramps, 648, are read by bank 6 code only and sit in
  fixed RAM while bank 6 has 1,468 bytes free; kzpart keeps bank 4-6 data out by its KZRES46 reserve).
- KZRES46=100 (banks 4-6 filled further: free 172/1,554/156): links, gate 59,208 (+172): another local optimum, as
  KZRES7=-700 was.  Left at 640.
Priced and left:
- The flip wait (556/iter) is the Master's own 25 Hz cap, kept: a capped iteration costs 40 ms on both machines, so
  speed-ups in light iterations do not show in the gate.
- Stardust's index tax: the arrays are compared state in the BBC's layout; a pointer register per array is not free
  (both sets are full), absolute operands would need the loop unrolled per star (~9K), a private interleaved copy
  costs its mirror writes.  The star records (rasteriser-private) page-aligned with one L: ~120, every reader to change.
- The disc layer's old-span arrays (IX+-&60, 192 apart, INC IX a row) as page-aligned arrays with IXH/IXL holding the
  buffer's two pages (LD B,IXH : LD A,(BC)): ~300, all of 22_raster3's row paths and the frame layer's readers to change.
- Interrupts: R6 and R7 must both change twice a frame with a 24-row view and a 15-row dashboard section (a constant
  R7 needs the vsync section to be the longest); the three empty handlers are at their 17 NOPs.
- MALW by PUSH (4.5 against 5 NOPs a byte, less the SP set-up): nothing.  R_STARPLOT's (IX+k) as absolute loads: 20.
Result: gate POISON=0 59,081 -> 59,067 (the vsync change alone; relayout noise is larger), live+POISON pass, farcheck
0 / --all 0, 36 cov + s00592 s00629 s00633 IDENTICAL (scratch replayall.sh: replay.sh with each session's live.dead).
Banks 4/5/6 free 554/323/1,776, bank 7 122, runtime 0.
- The sun's partial MALC copy was reverted: it passed both gates, but the first six session replays differed in
  INWK+13 (&A9) alone, live at the snapshot on 8 to 1,808 iterations a session (screens identical): something reads
  the last slot's INWK+13 before the next MALC when that slot is the sun.  The gate's masks never show it; a change
  that leaves INWK different needs the sessions, not the gate.
Parity is not reached and this round does not close it: 3,709 NOPs remain.  What could: bank-7-visible bytes at no
crossing cost for the 960 bytes of tables (~160), the disc layer's page-aligned old-span arrays (~300), the star
records (~120); beyond that the port needs savings the Master does not have, of the circle engine's kind.

## Parity round integrated (22-23 December 2026, on master 52bcaa8)
The five parity branches merged one at a time (docs/parity/<area>.md has each one's account), gated after each:
| merge | branch tip | own gate | gate POISON=0 after it | notes |
|---|---|---|---|---|
| layout / interrupts | 39e594b | 58,723 | 58,723 (the same tree) | |
| stardust | bb38b62 | 58,181 | 57,875 | the stardust's 1,024 bytes of tables: the layout's seed no longer linked (bank 6); kzlayout.sh at 200/-900 |
| disc | 2e293ac | 58,383 | 57,333 | SZQ4 default 0 (below); link_tail.py hooks fix (below) |
| logic | 0465b27 | 58,609 | 56,911 | |
| frame | 19188bd | 58,848 | 56,715 | |
| relayout | | | **56,639** | relayout.sh (fresh weights), kzlayout.sh (reserves 150/-900, then 100/-1100 on a second round: the same partition) |
The savings add: the five own savings sum to 2,591 (59,067 to 56,476); the merged tree has 2,428, less the 195 of
Grind5's tables given back (SZQ4=0) and a little partition noise.
Three things the merges needed:
- **SZQ4=0** (22_raster3.py's default, was 1 on the layout branch): the disc branch's layers (tzl, sz1_f, the strips'
  masks) are exact-text replacements written on wr9's form, where the strips' row base comes from the zrl pair and L stays
  inside the row's 64 bytes.  With Grind5's szqx / szyp pages the base is another form and the asserts fail; adapting
  the layers to it would change what they rely on.  The 960 bytes of tables go back to the partition (the layout agent
  priced them at -195 against ~0.2 NOPs a byte of evicted code); on this tree they would not fit anyway (banks 4/5/6
  free 160/158/31 before the disc merge with them).
- **link_tail.py hooks**: _b7xauto moves bank-7 runs into fixed RAM, and after the disc merge RDK and DKS5 (LB4_BB77,
  LB4_BB5F) were in one at &AFC8-&AFE1, hooked with page 3: cpce never saw a key read and the gate sat on the title
  screen at iteration 0.  A hooked label outside its segment's window is now hooked at its fixed address (page -1).
- **link_tail.py stock windows**: an item that grew after the pass that measured it ran into its window's row 31 (the
  window's end is padded to the next 2K block, so no DS went negative and nothing said so).  On the merged build
  M:234C's item (gmtfl, 72_gM) ended at &47C1 in bank 5, the high byte of its JP LM_22D4 under zret0's EXX; session cr2
  jumped into &D946 with bank 7 unmapped at iteration 2031.  The gate never runs that path: only the replays showed
  it.  Each placed item now has an ASSERT on its window's end, and the link passes again when one overruns.
Result: gate POISON=0 59,067 -> 56,639 (-2,428), live+POISON pass, farcheck 0 / --all 0, all 39 session replays (36 cov + s00592 s00629 s00633, one at a time, each session's live.dead) IDENTICAL through their full event counts (state + both framebuffers).
Banks 4/5/6 free 106/492/214 (the link's count), bank 7 74 (seg3.bin 16,310), runtime 77; reserves 100/-1100
(tools/kzres.txt).  Disc rebuilt (mkdsk.py --game): BOOT=1 reaches the entry with the loader tail's 55 bytes different, as before, and the live+POISON gate passes from the boot (56,639).
Against the target (55,120): 1,519 left.  Not taken, from the branches' notes: the stardust's index tax (~540 against
the Master), the disc layer's ~0.6K (strips in line or the 4-page szqx, each ~200 NOPs for bytes the banks do not
have), the logic's ~800 (in-line MADs and MVS5 pairs, ~1.5K bytes of bank 4), the frame layer's ~600 of glue, the
interrupts' structure (790 against 244) and ~200 of far calls.  The free bytes are the binding constraint now: every
remaining item of size is paid in bank bytes, and banks 4-7 have ~890 between them.

## Stardust x = -0 from a carry (23 December 2026, on master f833e0c)
Regression sessions s00959 (career-optimal) and s00963 (career-fair) on build b76547cbde44 (f833e0c) each differed
at one iteration, screens identical: SX+14 (&0BAE) and SX+19 (&0BB3), x_hi of a stardust particle, CPC 0 against the
BBC's &80 with x_lo 0.  Both are a respawned star at x_hi &78-&7D: x + x*q and the roll carry it to &7Fxx, and a
nonzero pitch term carries that into bit 15, &8000.  The 6502 adds raw there (stlp's ADC, or ADD's same-sign add1) and
keeps -0 (|x_hi| = 0 is no kill, so it is stored).  The CPC stardust (40_logic) sends x_hi = &80 to lz_kx by the
private mzXS's 0 at &80, and lz_kx set SX = 0 whenever x_lo = 0: right only for the other way to &8000, a -0 that the
pitch skips (a +0 term: the 6502's ADD of +0 to -0 gives +0).  Introduced by the stardust branch's 4c4f099 ("pitch
skip falls through": before it mz6k tested for -0 itself), merged with bb38b62.  None of the 39 replays nor the gate
has a star that crosses &8000 like this.
Fix (hand-written): lz_kx makes x = &8000 +0 only when the pitch term was +0, by mz6's own test: 2m < mz_t's patched
threshold (m = |y_hi| after the roll, D' at lz_kx in every path, mz_a0's and the o8 ones too; for beta = 0 the
threshold is 255, so always; for beta >= 9 a nonzero term is exactly 2m >= the threshold as well).  A negative x minus
the term never makes &8000 (mz6n's tie gives +0, as MU8), so the only &8000 kept is the carry's, as on the 6502.
x_lo comes from E (no IX load) and the 0 stored is E: +9 bytes in the rare path, 0 NOPs on the hot one.  No mask changed.
The +9 bytes changed the runs' hashes (tools/runsz.txt), so the plain link annealed to another partition that did not
pack bank 4; one link with KZSA=0 (the seed partition as given) wrote fresh run sizes, copied to tools/runsz.txt, and
the plain link then keeps the seed's partition (annealing: nothing better than cut 9.39).
Result: gate POISON=0 56,639 -> 56,637, live+POISON pass, farcheck 0 / --all 0; banks 4/5/6 free 106/492/205, bank 7 79 (seg3.bin 16,305), runtime 77.
Sessions: s00959 and s00963 IDENTICAL through their 20,000 / 24,000 events, and all 39 (36 cov + s00592 s00629 s00633,
one at a time, each session's live.dead) IDENTICAL through their full event counts (state + both framebuffers).
Disc rebuilt (mkdsk.py --game): BOOT=1 reaches the entry with the loader tail's 55 bytes different, as before, and the
live+POISON gate passes from the boot (56,637).

## The lens flare in every view (24 December 2026, on master c2726d4)
The sun in the rear view had no flare: f_flt (61_frame2.py gzft0, from the Master's gfx-flare6.asm) ORed VIEW (&0877)
into its on-screen test, so the flare drew in the front view only.  The test is gone (LD A,(0x0877) and the OR became
LD A,(HL): -3 bytes); the flare now draws whenever SUN drew the sun this frame (GSUNON) with its centre on the screen,
in any view.  Nothing else it reads depends on the view: F_SUX / F_SUY are F_PLANET's copy of SUN's K3 / K4, the
projection in the view being drawn; FL_BEH comes from f_sec and the probes read this frame's back buffer; the dirty
extents are this buffer's (f_bufpatch, called first), and K mode's k_clear / R_MARKDIRTY take the flare's rows as in
the front view, so a view change leaves no flare behind (the buffer's next frame clears it by its extents).  It writes
only the renderer's scratch (&0E-&27, dead at every snapshot) and the screen.
Result: gate POISON=0 56,637 (unchanged: the gate's flight never draws the flare), live+POISON pass, farcheck 0 / --all
0; banks 4/5/6 free 106/492/205, bank 7 83 (seg3.bin 16,301), runtime 77 (the partition as before; no relayout).
Sessions (frozen copy, one at a time, each session's live.dead): state IDENTICAL in all 39 through their full event
counts; framebuffers IDENTICAL in 18 (cr2 cr3 cs2 mn1 mn2 pb1 pb2 pc1 pm1 pn1 pn2 ps1 ps2 px1 py1 sc1 sv1 s00633).
The other 21 differ in screens only, against bbc.screens made by the old reference (solid-elite-bbc-master ac16ec3,
which has the same front-view test): dd1 241 iterations, dj1 455, dm4 189, dm5 63, dm7 173, dn1 242, eq1 124, eq2 19,
kc2 63, kc3 189, md1 140, mf1 95, mk1 27, pl1 115, pr1 285, pt3 199, px3 69, sv2 70, tr1 205, s00592 512, s00629 138.
Every differing iteration has VIEW 1, 2 or 3 (the sun in the rear or a side view) but for two short runs right after a
rear-view run (mf1 8148-8151, pt3 4671-4680: VIEW 0, buffer 0 only, the last rear-view frame still in that buffer).
Against a scratch copy of ac16ec3 with f_flt's LDA VIEW dropped (built with beebasm; unpatched it rebuilds the reference
disc byte for byte), the BBC replays of all 21 (each session's commanders added to the patched game disc as
tools/cmdr.py does) read every event (bad events 0), and the CPC replays are IDENTICAL to them through their full
length, state and both framebuffers.  The Master port's own fix is the back-port's (elite_master_bp); the session
references (bbc.screens) are still the old ac16ec3 ones.
Disc rebuilt (mkdsk.py --game): BOOT=1 reaches the entry with the loader tail's 55 bytes different, as before, and the
live+POISON gate passes from the boot (56,637).
