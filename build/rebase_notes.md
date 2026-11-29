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
