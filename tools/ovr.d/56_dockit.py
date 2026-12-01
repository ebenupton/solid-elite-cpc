# DOCKIT (M:78A6): JSR TA2 : LDA Q : STA K. On the BBC TA2 falls into NORM, which leaves Q = SQRT(XX15^2) (LL5) of the
# vector TA2 made from K3; DOCKIT keeps it in K for the K >= 157 test at 78C6 (then TYPE's sign: PH3 or PH2). The native
# NORM (50_b4.py, B4:A3F1) keeps the root in D and stores no Q (no other caller reads it, and Q is not stored on its hot
# path). So the CPC's K here was a stale Q: session s00007 (gal1, iter 7676) had K &9F on the CPC, &0D on the BBC, and
# took 78CA where the BBC did not (harmless there: TYPE &0E, positive, and PH2 either way; with TYPE negative it would
# have gone to PH3). Here: Q made again from K3 (NORM doesn't touch K3): TA2's vector, the sum of squares as NORM's
# front makes it (QSL/QSH at LM_7000, indices 2x), then the floor of its square root by odd numbers (the sum is under
# 3 x 127^2, so at most 219 steps; DOCKIT only, never in the gate). X and Y are dead here (TAS2 and LDY #10 next).
# (In an RTX block, called: inline, its 75 bytes in DOCKIT's unit moved kzpart's layout, 60285 NOPs/iter)
O('M',0x78A9,0x78AD,'CALL dkitq')
RTX.append('''dkitq:
LD A,(0x15)
SRL A
LD HL,0x16
OR (HL)
ADD A,A
LD E,A
LD A,(0x18)
SRL A
LD L,0x19
OR (HL)
ADD A,A
LD L,A
LD H,HIGH(LM_7000)
LD D,H
LD A,(DE)
ADD A,(HL)
LD C,A
INC H
INC H
LD A,(HL)
LD L,E
ADC A,(HL)
LD B,A
LD A,(0x1B)
SRL A
LD HL,0x1C
OR (HL)
ADD A,A
LD L,A
LD H,HIGH(LM_7000)
LD E,A
LD A,(DE)
ADD A,C
LD E,A
INC H
INC H
LD A,(HL)
ADC A,B
LD H,A
LD L,E
LD DE,1
LD C,D
dkitq1:
OR A
SBC HL,DE
JR C,dkitq2
INC C
INC DE
INC DE
JR dkitq1
dkitq2:
LD A,C
LD (0x79),A
LD (0x56),A
LD B,0
LD D,B
RET''')
