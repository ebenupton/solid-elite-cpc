# Native Z80 for B4: TAS2/TAL2/TA2 (normalise K3 into XX15, then falls into NORM).
# The shift count is the leading-zero count of W = (OR of mids):(OR of los)|1; W runs in IX, the three
# 16-bit vectors in HL, BC, DE.  (size) TA2 (A3DC, the docking computer's entry: never in the gate) loads them unshifted
# and shares the stores (NORM, next, writes B C D E before it reads them).  The shifted K3 and K3+9 are not stored back (dead: nothing reads them before they
# are written again).  (R6) W is made from the loaded registers, not by a second pass over memory.
O('B4',0xA3B9,0xA3F1,'''LD HL,(0x14)
LD BC,(0x17)
LD DE,(0x1A)
bzta0:
; (speed, parity round) the shift count on A = the OR of the three high bytes (ADD A,A, 1 NOP, for ADD IX,IX);
; all three 0: the low bytes move up at once (the 6502's first eight shifts), then SLA on them alone (all six
; bytes 0: no shift changes them)
LD A,H
OR B
OR D
JR NZ,bzta1
LD H,L
LD B,C
LD D,E
LD A,H
OR B
OR D
JR Z,bzta2
bzta5:
ADD A,A
JR C,bzta2
SLA H
SLA B
SLA D
JR bzta5
bzta1:
ADD A,A
JR C,bzta2
ADD HL,HL
SLA C
RL B
SLA E
RL D
ADD A,A
JR C,bzta2
ADD HL,HL
SLA C
RL B
SLA E
RL D
JR bzta1
LB4_A3DC:
LD HL,(0x14)
LD BC,(0x17)
LD DE,(0x1A)
bzta2:
LD A,H
SRL A
LD HL,0x16
OR (HL)
LD (0x4A),A
LD A,B
SRL A
LD L,0x19
OR (HL)
LD (0x4B),A
LD A,D
SRL A
LD L,0x1C
OR (HL)
LD (0x4C),A
bzta3:''')

# H_MVS4 (M:7F4C) is dead: its only caller (B4:B2B8) is inside the native MVEIT, which inlines it.  Its
# JMP MV5 would otherwise bind M's unit to MVEIT's entry for the partitioner.
# (H_MVS4 is gone upstream: the half steps are in MVS5)

# TT51 token scan (B4:9782-9791): HL walks the token table directly instead of being rebuilt from the
# SMC base + Y for every byte.  The 6502 carry is parked in B bit 7 (RR B, B=0 on entry) so the scan can
# use XOR A / CP (HL); SLA B restores it and re-zeroes B on every exit.  OB4_9809 stays the low operand
# byte of the LD HL (OB4_9809+1 = page, patched by 9755/975C/9774).
O('B4',0x9809,0x9819,'''RR B
DB 0x21
OB4_9809:
DW LHZ_D371
ADD HL,DE
XOR A
tt51z_lp:
CP (HL)
JR Z,tt51z_z
INC HL
INC E
JR NZ,tt51z_lp
DEC HL
LD A,(HL)
SLA B
JR LB4_97DA
tt51z_zw:
SLA B
JR LB4_97E1
LB4_9816:
DEC C
JR NZ,LB4_9809
JR LB4_9819
tt51z_z:
INC HL
INC E
JR Z,tt51z_zw
DEC C
JR NZ,tt51z_lp
INC C
SLA B
DEC C''')

# MU8K (9054-907C; the compiled RTS at 907C stays: no item starts at 907D): (A X) = (S R) - (T1 P) sign-magnitude, sign flipped by T (the stardust's subtract path).
# Flags are dead at both callers (live.py: A X Y out), so the 6502's CLC and final N/Z/C are not made.
# (R7, size) the same computation as MU8 (M 7F8A, 40_logic: same operands R S P T1 T, the same A, C, HL = 124 and
# D = 0 at its exits), so MU8K is a tail jump to it (MU8K's only caller is PIX1's B4 8915: no gate iteration).
O('B4',0x9054,0x907C,'''@J LM_7F8A''')
