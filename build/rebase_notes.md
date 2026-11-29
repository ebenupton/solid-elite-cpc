# Rebase onto upstream ac16ec3: running notes

Always: ELITE_SHARED=/Users/ebenupton/elite_cpc_up/.  Helper scripts (scratchpad): labs.py (labels in a range), om.py
(old map:addr -> label+offset -> new), cmpov.py (master's effective overrides vs current OV), dif.sh (old vs new source).
Note: rebase_map's amap aligns by source text, so a routine inlined upstream maps to its inlined copy (pm_mul16 -> A50C,
pms_core -> A558): check amap-derived labels by name.  rebase_text also rewrote some hex constants that are not
addresses (30_planet LD HL,0x9579 = opcode bytes LD A,C / SUB L: reverted).

## Planet (B7 meridian, 30/31/32_planet)
- Kept native: pc_circ (32, A500-AA87, now with pms_core appended as pz_pmscore: pms_core is inlined upstream),
  maths (30, AA87-ADB5: pm_fdiv16's native code kept as pz_fdiv16, pc_mul/pc_sq appended with LB7_AC31/LB7_AD1F:
  upstream they fall into pm_mul16/pm_sq16), pm_isqrt (31), PC_ROWS (30, AEF2-B522), pf_tilt (31), pft_add removed.
- B7 variables remapped by name+offset (b7fix.py); gone upstream -> private: pm_a32/pm_K2 (now in wr) -> pzv_a32,
  pc_tw -> pzv_tw; the engine's private scratch (was pm_zsave, 23 bytes; upstream pm_zsave is 4 bytes, PF_HOOK's
  XC/COL/YC/QQ17 save) -> pzv_zs.
- OFF (compiled): PF_HOOK..pf_beach (31, B806): new record policy (pf_hold: kept records in deep space on odd MCNT),
  4-byte pm_zsave.  The old zero page save/restore overrides in 30 are dropped.

## Rasteriser
- ANDY: phase B native 8000-81C8 (20); R_POLY 8-bit native 81C8-82C5 (60 _PA, + STZ F_DROK, + gzp_e8c replacing
  the gone r7_e8c: r7_esgen + old register results); r_ex/r_exj/r_exr 82C5-82CC native RET (only the compiled 16-bit
  path reaches it, with r_exj = r_exr); 82CC-8439 compiled (16-bit path's r7_go8, r_lz, r_lsh; 8-bit parts dead);
  _PCB 8439-8466, _PCL 8496-851A.
- Disc window: r_dmb 8242-8411 (22 _tzt); rs_put+r_sw 8411-84EC (21, rs_put now native too); r_drg 8A02-8C3F;
  R_DISCROWS head 8019-808C (r_crep5 inline).  frow/row1/k_rows: upstream row1 is no longer a subroutine (exits
  through r_xw &8000 to the caller's loop): native frow 8D58-8DB0 (loops on C=E), row1 native as zrow1 (8DE5-8EC2),
  k_rows native (8EC6-8EF7), r_xwr -> RET, r_xwd/r_spl/r_fgl (8000-8019) -> zbadcall stub, r7_rowrep's r_xw stores
  dropped (ovr.py 8D3B-8D51).

## Since the link (session 2)
- rt.asm: rebase_text had rewritten two CRTC I/O constants (LD BC,0xBD0A / 0xBD00) as addresses: restored.
- x6z: pxpat IMMFIX addresses remapped (2FAB/2FB4/2FB0/2FB9); RUNSLOT emptied (old JSR-into-run sites gone);
  JSLOT += stle (M:3BCB), stlm (M:3BEE) (STARS1 copies hstp's opcode into them); FOR variables (n, x..) in EQUB
  expressions are not labels (a B7 label 'n' made the QS tables symbolic).
- ovr.py: stl_pat native (writes the three multiply templates' operands, a flag instead of the BRA opcode patch),
  MLSA/MLS2A/MLSB heads test the flag; STARS1's patch of stlk's BNE (DELTA = 255 only) dropped.
- Stardust (STL1, MLUQ, mlbz.., stld..) compiled: the STLZT divide cache is live state; upstream code exact.
- link.py: &1E00 area removed (STLZT); M:7000 (QSL/QSH) forced to an even page; data whose address is stored
  to a SCRZP pointer kept in fixed RAM (as kzpart already decided; link.py did not); ZXL check skips table
  lookups (LD H,HIGH t / LD L,r / LD A,(HL)); ZXLOK=1 lets a link with ZXL warnings through (debug only).
- MVEIT native: planet half steps (b4c11a0): planets call the compiled MVS5 (native MVS5 off); MV40 native: K2's
  low byte no longer carries in (c1751b9).  H_MVS4 gone.  DVID4 moved to B4 (native kept).  H_CIRC range to
  282A (it fell into the compiled tail and ran PF_HOOK twice); H_CIRC no longer clears FLAG.
- LL9: native LL48 kept; LL42P and LL48G do the old transpose (upstream no longer transposes XX16); LL42M dead.
- Compass (SPS2..SP2 9A32-9A84, cpdot native 9A84-9AF9), F_FRAME zero page save/restore 84D1-85C6 / 8649-873E
  (upstream no longer keeps &D4), F_SHIP 8305-842D + docking star suppression (38d6769), F_PLANET 8469-84A2.
- Frame text steps (_TX, B6:9350) compiled (69bea80 rows f_tlo..f_thi); gz_mdy moved into the sights override.
- r_pset/r_psetm/r_pdr (B5:AFC0-B000) native with the RZ_T6 mask entry (f9ca9f0).
- B7c Ghy: BEQ into LDA #&60's operand (RTS) -> RET Z.
- Planet: pc_circ compiled (native records' K0 differed); the native maths (30, AA87-ADB5) disagree with the
  compiled pc_circ too: compiled (open problem: find the difference; big speed item).  pm_isqrt compiled (leaves
  &23-&26 as upstream; F_FRAME's save makes them live).  PMQH's table pages in &1D/&1F translated to the BBC's
  &70/&72 after the circles (pfh3).  PC_ROWS native kept, but its 'records unchanged' cache (keyed on the old
  pm_zsave byte and MCNT) is disabled: records change every frame now (speed item: key it on the records).
- Debug tools (scratchpad): align2.py (stream diff of CPC labels vs BBC trace), cnt.py, lastwrite.py,
  firstread.py; cpce MEMDUMP=iter SCRDIR=prefix dumps all CPC RAM at an iteration; reftrace.mjs with
  DUMPIT=n DUMPSTOP=n OUT=scratch dumps the BBC's memory at iteration n.
- Iteration 1295 screen difference: the ship faces' colours came from a different light vector (LLT): L_SUN is
  compiled (sun parking) but the native lighting helpers (52_b4light lv_ll/lv_rot/lv_mul) expect the old native
  L_SUN's register interface: lighting compiled too (the MVEIT body that sat in the lighting override moves
  into MVEIT's).  Speed item: native L_SUN with the parking test, then the native helpers back.
- f_discs range fixed (886D-88F5).
- More debug: cpce PCDUMP=z80addr PCDCFG=cfg PCDIT=iter (prints polygon edge tables/colours at a PC; edit the
  printf for other data), SCRALL=1 (every iteration whose screen differs); reftrace2.mjs ALLW=1 records every
  write (banked RAM too) in the .w file.

## GATE PASS (f4212b0): live+POISON, 10000 iterations, 105,892 NOPs/iter, no assembler errors
Last fix: the native f_bufpatch now also patches the (compiled again) text steps' ft_wd1/ft_wd2 operands (the
text overlay was redrawn a frame late: screen difference at 4480); fpl1's GSUNON comes from ff_stars (docking).

### Overrides switched off (tools/rebase_off.json), now compiled: candidates for native rewrites (speed)
- B7:B806 PF_HOOK..pf_beach (new record policy, pf_hold)
- M:392C, M:3A62, M:3B8B, M:3BCD: stardust STL1/MLUQ/mlbz../stld.. (STLZT divide cache, live state)
- B4:BBC3 S_SUN head (gone) and L_SUN (sun parking)
- B6:9350 text steps _TX (f_tlo..f_thi tracking)
- M:3E2E MVS5 (planet half steps)
- B7:A500 pc_circ (+ pms_core)
- B7:AA87 planet maths (pm_fdiv, pm_mul16, pm_sq16, pm_mul8, pc_mul, pc_sq)
- B7:ADB5 pm_isqrt
- B4:BD26 lighting helpers lv_ll/lv_rot/lv_mul (their register interface is the old native L_SUN's)
Also disabled inside a kept override: PC_ROWS's 'records unchanged' cache (30_planet, JR zcmiss).

### Open problems / next steps (speed: 105.9k -> 60.3k target)
- PC_ROWS cache (master 47e5a87: native PF_HOOK bumped a records version at pm_zsave+20; PF_HOOK is compiled now, so nothing bumps it): re-key it on the records themselves (PC_N, pc_inv, the PCB slots) plus the disc rows kept
  flag (LB6_B804) and the window: the old key (pm_zsave byte, MCNT) is invalid with records every frame.
  Measured: cache off cost about +80k NOPs/iter at the time (166k vs 86k), so this is the first item.
- Native maths (30_planet AA87-ADB5) disagree with the compiled pc_circ: record K0's top byte off by one at
  iteration 61 (pv_rc and pm_tq equal): find which routine (pc_mul/pm_mul16 most likely) and restore.
- Native pc_circ (32) produced a different K0 as well (same maths): restore after the maths.
- Native L_SUN with SUNPF/SST parking test, then the lighting helpers back on.
- Native PF_HOOK with pf_hold/pf_note (upstream policy), MVS5 with BIT TYPE half steps, stardust STL1 with the
  STLZT cache (must keep exact tag semantics), text steps with f_tlo/f_thi.
- Native pm_isqrt must leave pmi_n/pmi_c (&23-&26) as upstream (F_FRAME's save keeps them live).
- Upstream speed-ups not yet mirrored natively: LL9 inline parts (CPC native already fast), L_REC in line,
  the circle engine's PC_ROWS row heads (native PC_ROWS is its own algorithm).
- Dead code still compiled (space): A:82CC-83CE (8-bit r_e8 path, stubbed), B5:9861 r_pdiv (stubbed),
  B4:A99A LL42M (RET).  Code space is tight: turning off more natives overflows the 8 segments.
- Tools: tools/at.sh's differential compare gets lost on WSCAN waits and native code; the scratchpad aligners
  (align2.py etc.) were more useful.  reftrace2.mjs: ALLW=1, 0x1F1E low-RAM limit.  The BBC trace iteration
  numbering is one less than cpce's 'iter' at the same point (cpce counts the iteration ending at MLOOP n as n).
