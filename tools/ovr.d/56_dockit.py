# DOCKIT (M:78A6): JSR TA2 : LDA Q : STA K. On the BBC TA2 falls into NORM, which leaves Q = SQRT(XX15^2) (LL5) of the
# vector TA2 made from K3; DOCKIT keeps it in K for the K >= 157 test at 78C6 (then TYPE's sign: PH3 or PH2). The native
# NORM (50_b4.py, B4:A3F1) keeps the root in D and stores no Q (no other caller reads it, and Q is not stored on its hot
# path). So the CPC's K here was a stale Q: session s00007 (gal1, iter 7676) had K &9F on the CPC, &0D on the BBC, and
# took 78CA where the BBC did not (harmless there: TYPE &0E, positive, and PH2 either way; with TYPE negative it would
# have gone to PH3). Here: Q made again from K3 (NORM doesn't touch K3): TA2's vector, the sum of squares as NORM's
# front makes it (QSL/QSH at LM_7000, indices 2x), then the floor of its square root by odd numbers (the sum is under
# 3 x 127^2, so at most 219 steps; DOCKIT only, never in the gate). X and Y are dead here (TAS2 and LDY #10 next).
# The site keeps its six bytes (CALL dkitq : LD (K),A for LDA Q : STA K), and dkitq (src/rt.asm, fixed RAM below RTMIN)
# is in no kzpart unit: any change to a unit's size moved kzpart's layout and cost speed (inline in DOCKIT: 60285
# NOPs/iter; a CALL to an RTX block: 60284, the block then bound into DOCKIT's unit; a far @C to it: 60318).
O('M',0x78A9,0x78AD,'CALL dkitq\nLD (0x56),A')
