# gB4 grind (December 2026): compiled B4/B7 ranges rewritten by hand (label prefix gc). Written for size; the warm
# paths (CLIP2's visible case, ~0.12/iter) also for speed. Each block keeps A, X (C), Y (E), carry and memory where a
# caller or a later reader uses them (notes per block). Bytes before/after: NOTES.md "gB4 grind".

import os as _os
_GS=_os.environ.get('GBSKIP','').split(',')
def _O(mp,a,b,t=''):
    if f'{a:04X}' in _GS: return
    O(mp,a,b,t)

# ---- B4 LL72 / SPLV / S_SHIP / SHAND / LL118..LL129 / CLIP (LL145) / LSCLR, B298-B59D (shdj/shdk tables computed).
# CLIP exits: carry (set = not visible), XX15..XX15+3, XX13, SWAP, Y kept; A = XX12 on the visible exit; X and the
# temporaries Q R S T XX12+2..5 are not left as the 6502 leaves them (no reader: G_LINE/F_LINE and BLINE reload).
# S_SHIP keeps A/X/Y/flags as the 6502 (they can reach LL9's caller through H_EE31's RTS); SHAND leaves Y = shdj[X].
# (R6) SHAND's scratch (&1DDB-&1DDE: in no snapshot, read only here) is kept in registers and on the stack.
_O('B4',0xB298,0xB59D,'''LD A,(0xBB)
BIT 5,A
JR NZ,gc_72
LD A,0
LB4_B2A7:
@J LM_288E
gc_72:
SET 3,A
LD (0xBB),A
LB4_B2A4:
@J LB4_984F
gc_splv:
LD A,(0xBB)
AND 0x20
RET NZ
LD HL,(0x14)
LD (0x1DD7),HL
LD HL,(0x16)
LD (0x1DD9),HL
LD HL,0xFFFF
LD (0x14),HL
LD (0x16),HL
LD A,L
LD (0x1DD5),A
RET
LB4_B2C2:
LD A,(0x85)
CP 8
JR NZ,gc_ss1
@C gc_splv
gc_ss1:
LD A,(0x1DD5)
OR A
JR NZ,gc_ss2
LB4_B2D0:
@J LM_2698
gc_ss2:
XOR A
LD (0x1DD5),A
@C LB4_B2F7
LB4_B2D9:
@C LM_2698
LD A,(0x85)
CP 8
CCF
RET NZ
LD HL,(0x1DD9)
LD (0x16),HL
LD HL,(0x1DD7)
LD (0x14),HL
LD A,L
LD C,0
DEC C
RET
LB4_B2F7:
LD HL,0xB2
LD A,(HL)
AND 0x7F
LD D,A
LD C,0
LD L,0xB4
LD A,(HL)
AND 0x7F
CP D
JR C,gc_sh1
LD D,A
LD C,2
gc_sh1:
LD L,0xB6
LD A,(HL)
AND 0x7F
CP D
JR C,gc_sh2
LD C,4
gc_sh2:
LD A,C
ADD A,2
CP 6
JR C,gc_sh3
XOR A
gc_sh3:
LD E,A
ADD A,2
CP 6
JR C,gc_sh4
XOR A
gc_sh4:
LD D,A
@C gc_shp
PUSH AF
LD A,E
LD E,D
LD D,A
@C gc_shp
NEG
POP HL
ADD A,H
LD HL,0xB2
ADD HL,BC
XOR (HL)
AND 0x80
RRCA
RRCA
OR 0x40
LD (0x1DD6),A
LD E,D
LD D,0
RET
gc_shp:
LD H,0
LD A,0xA6
ADD A,E
LD L,A
LD A,(HL)
LD (0x79),A
LD A,0xAC
ADD A,D
LD L,A
LD A,(HL)
LD L,0x79
PUSH DE
LD D,A
XOR (HL)
RES 7,(HL)
PUSH AF
LD A,D
AND 0x7F
@C LM_7E67
POP HL
POP DE
BIT 7,H
RET Z
NEG
RET
gc_123:
LD A,(0x7C)
OR A
JR Z,gc_12d
JR gc_12m
gc_120:
LD A,(0x7C)
OR A
JR NZ,gc_12d
gc_12m:
SCF
gc_12d:
SBC A,A
LD C,A
EX DE,HL
LD A,(0x52)
LD B,A
LD A,(0x53)
XOR H
PUSH AF
BIT 7,H
JR Z,gc_12b
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
gc_12b:
INC C
JR Z,gc_mul
gc_div:
LD DE,0xFFFE
gc_dv:
ADD HL,HL
LD A,H
JR C,gc_dv1
CP B
CCF
JR NC,gc_dv3
gc_dv1:
SUB B
LD H,A
JR NC,gc_dv2
DEC L
gc_dv2:
SCF
gc_dv3:
RL E
RL D
JR C,gc_dv
JR gc_fin
gc_mul:
LD DE,0
LD A,B
JR gc_m3
gc_m1:
ADD A,A
JR NC,gc_m2
EX DE,HL
ADD HL,DE
EX DE,HL
JR gc_m3
gc_m2:
JR Z,gc_fin
gc_m3:
SRL H
RR L
JR gc_m1
gc_fin:
LD B,0
POP AF
OR A
RET M
XOR A
SUB E
LD E,A
SBC A,A
SUB D
LD D,A
RET
gc_118:
LD HL,(0x4A)
BIT 7,H
JR NZ,gc_11n
LD A,H
OR A
JR Z,gc_134
DEC H
gc_11n:
; (size) x < 0 and x > 255 share the y step: x clamps to 0 or 255 by the sign of H, kept on the stack
PUSH HL
EX DE,HL
@C gc_120
LD HL,(0x4C)
ADD HL,DE
LD (0x4C),HL
POP AF
RLA
SBC A,A
CPL
LD L,A
LD H,0
LD (0x4A),HL
gc_134:
LD HL,(0x4C)
BIT 7,H
JR NZ,gc_13n
LD DE,0xFF40
ADD HL,DE
RET NC
gc_13n:
; (size) y < 0 and y > 191 share the x step: y clamps to 0 or 191 by the sign of H (the callers read no flags)
PUSH HL
EX DE,HL
@C gc_123
LD HL,(0x4A)
ADD HL,DE
LD (0x4A),HL
POP AF
RLA
SBC A,A
CPL
AND 0xBF
LD L,A
LD H,0
LD (0x4C),HL
RET
LB4_B470:
XOR A
LD (0x0C22),A
LD A,(0x4F)
LB4_B477:
LD HL,0x51
OR (HL)
LD C,0xBF
JR NZ,gc_107
DEC L
LD A,C
CP (HL)
JR C,gc_107
LD C,0
gc_107:
LD A,C
LD (0x83),A
LD L,LOW(0x4B)
LD A,(HL)
INC L
INC L
OR (HL)
JR NZ,gc_83
DEC L
LD A,0xBF
CP (HL)
JR C,gc_83
LD A,C
OR A
JR NZ,gc_108
gc_146:
LD A,(0x4C)
LD (0x4B),A
LD A,(0x4E)
LD (0x4C),A
LD A,(0x50)
LD (0x4D),A
OR A
RET
gc_109:
SCF
RET
gc_108:
LD L,LOW(0x83)
SRL (HL)
gc_83:
LD A,(0x83)
RLA
JR NC,gc_115
LD A,(0x4B)
LD L,LOW(0x4F)
AND (HL)
RLA
JR C,gc_109
LD A,(0x4D)
LD L,0x51
AND (HL)
RLA
JR C,gc_109
LD A,(0x4F)
DEC A
LD L,A
LD A,(0x4B)
DEC A
OR L
RLA
JR NC,gc_109
LD HL,(0x4C)
LD BC,0xFF40
ADD HL,BC
LD A,H
LD HL,(0x50)
ADD HL,BC
LD B,0
OR H
RLA
JR NC,gc_109
gc_115:
PUSH DE
LD HL,(0x50)
LD DE,(0x4C)
OR A
SBC HL,DE
EX DE,HL
LD HL,(0x4E)
LD BC,(0x4A)
OR A
SBC HL,BC
LD B,0
LD A,H
XOR D
LD (0x7B),A
BIT 7,D
JR Z,gc_110
XOR A
SUB E
LD E,A
SBC A,A
SUB D
LD D,A
gc_110:
BIT 7,H
JR Z,gc_111
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
gc_111:
LD A,H
OR D
JR Z,gc_113
SRL H
RR L
SRL D
RR E
JR gc_111
gc_113:
LD (0x7C),A
LD A,L
CP E
JR C,gc_114
LD (0x79),A
LD A,E
LB4_B536:
@C LB4_A81B
JR gc_116
gc_114:
LD A,E
LD (0x79),A
LD A,L
LB4_B542:
@C LB4_A81B
LD HL,0x7C
DEC (HL)
gc_116:
LD HL,(0x7A)
LD (0x52),HL
LD A,(0x83)
OR A
JR Z,gc_138
RLA
JR NC,gc_x117
gc_138:
@C gc_118
LD A,(0x83)
RLA
JR NC,gc_124
LD A,(0x4B)
LD HL,0x4D
OR (HL)
JR NZ,gc_137
LD A,(0x4C)
CP 0xC0
JR NC,gc_137
gc_x117:
; (R7, size) swap (X1 Y1) and (X2 Y2) by a byte loop (C is dead here: gc_118's callees set it, CLIP leaves no X)
LD HL,0x4A
LD DE,0x4E
LD B,4
gc_xsw:
LD A,(DE)
LD C,(HL)
LD (HL),A
LD A,C
LD (DE),A
INC L
INC E
DJNZ gc_xsw
@C gc_118
LD HL,0x0C22
DEC (HL)
gc_124:
POP DE
@J gc_146
gc_137:
POP DE
SCF
RET
LB4_B597:
LD A,1
LD E,0
SCF
RET''')

# ---- B4 HLOIN (B4 8851-890B with TWFL/TWFR: masks computed) straight into the CPC screen row (zrl/zrh), not the
# BBC-layout SC through zxl.  Keeps Y, X1/X2 as the 6502 leaves them (swapped, X2 decremented); A, X, SC, T, R,
# YSAV are not left as the 6502 leaves them (the callers reload them).  (63_data's ylookup site at 886D is in here.)
_O('B4',0x8851,0x890B,'''CALL zacc_set6
LD HL,0x4A
LD A,(HL)
LD L,0x4C
CP (HL)
JR Z,gc_hle
JR C,gc_hl5
LD C,(HL)
LD (HL),A
LD L,0x4A
LD (HL),C
LD L,0x4C
gc_hl5:
DEC (HL)
LD A,(0x4A)
RRCA
RRCA
AND 63
LD C,A
LD A,(HL)
RRCA
RRCA
AND 63
SUB C
LD B,A
LD A,(0x4B)
LD L,A
LD H,HIGH zrl
LD A,(HL)
ADD A,C
INC H
LD H,(HL)
@S3
LD L,A
LD A,(0x4A)
AND 3
LD C,A
LD A,0xFF
INC C
gc_hm1:
DEC C
JR Z,gc_hm2
SRL A
AND 0x77
JR gc_hm1
gc_hm2:
LD C,A
LD A,(0x4C)
AND 3
LD D,A
INC D
LD A,0x88
gc_hm3:
DEC D
JR Z,gc_hm4
SRL A
OR 0x88
JR gc_hm3
gc_hm4:
LD D,A
LD A,B
OR A
JR NZ,gc_hm5
LD A,(0x11)
AND C
AND D
XOR (HL)
LD (HL),A
LD D,0
gc_hle:
SCF
JR gc_hl6
gc_hm5:
LD A,(0x11)
AND C
XOR (HL)
LD (HL),A
INC L
DEC B
JR Z,gc_hm7
gc_hm6:
LD A,(0x11)
XOR (HL)
LD (HL),A
INC L
DJNZ gc_hm6
gc_hm7:
LD C,D
gc_hm8:
LD A,(0x11)
AND C
XOR (HL)
LD (HL),A
LD D,0
gc_hl6:
JP zacc_clr6''')

# ---- B4 PIXEL2's JMP H_STAR and PIXEL / PX2 / PXOFF (894E-89B2): H_DOT's test in line (QQ11 OR GFORCE = 0: hdA,
# then G_PDOT as H_DOT's return drop would; (size) GFORCE is non-zero only inside HFS1, whose rings are circles:
# no PIXEL there), else the dot (or two rows when ZZ < 80) straight into the CPC screen.
# Exit as the 6502: A = the last screen byte written, X = x AND 3, Y kept.  (63_data's ylookup site at 895E is in here.)
# (R6) hdA (M 2F54, H_DOT's copy of A) is not stored: nothing reads it (G_PDOT takes A) and it is in no snapshot.
refs['M'].add(0x2F54); refs['B4'].add(0x8259)
_O('B4',0x894E,0x89B2,'''@J LM_2838
LB4_8951:
LD D,A
LD HL,(0x81)
INC L
DEC L
JR NZ,gc_px1
LD D,0
@J LM_26D1
gc_px1:
CALL zacc_set6
PUSH DE
LD L,D
LD H,HIGH zrl
LD A,C
RRCA
RRCA
AND 63
ADD A,(HL)
INC H
LD H,(HL)
@S3
LD L,A
LD A,C
AND 3
LD C,A
PUSH HL
LD HL,LB4_8259
ADD HL,BC
LD A,(0x11)
AND (HL)
POP HL
LD E,A
XOR (HL)
LD (HL),A
LD A,(0x82)
CP 0x50
CCF
JR C,gc_px9
LD A,D
AND 7
LD A,H
JR Z,gc_px7
SUB 16
gc_px7:
ADD A,8
LD H,A
LD A,E
XOR (HL)
LD (HL),A
gc_px9:
POP DE
LD D,0
JP zacc_clr6
LB4_89AF:
@J LM_285F''')

# BBC data bytes of map mp from a to a+n (for tables rebuilt in another order)
def _gcb(mp,a,n):
    d={}
    for it in items:
        if it.map==mp and it.end>a and it.addr<a+n:
            for k,v in enumerate(it.bytes): d[it.addr+k]=v
    return [d[x] for x in range(a,a+n)]
def _gcdb(v): return 'DB '+','.join(str(x) for x in v)+'\n'
refs['M'].add(0x74C4)

# ---- B4 ECBLB2 / ECBLB / SPBLB / bul* and their bitmaps, MSBAR and its colour/mask tables, TTX66 / BOX / BOS2 /
# BOS1 / CLYNS's head (8B5D-8CD1; CLYNS's clear is 10_platform's 8CD1 override, then 8CF2 below).  The bulbs and
# the missile blocks go straight into the CPC screen (rows 232-239 and 241-245) instead of BBC-layout SC through zxl;
# bitmaps as (left, right) byte pairs per row.  Exits as the 6502: bulbs A = 9, Y = &FF, carry kept; MSBAR X kept,
# Y = 0, A = 9, carry clear; BOX A = 9.  Scratch SC, T, dtv, dsx, dtmp, dpE, dpO, dmk are not written.
_e=_gcb('B4',0x8BAD,16); _s=_gcb('B4',0x8B9D,16)
_ms=_gcb('B4',0x8C37,8); _mk=_gcb('B4',0x8C3F,10)
_O('B4',0x8B5D,0x8CD1,'''LD A,32
LD (0x46),A
LB4_8B61:
LD DE,gc_ecbt
LD C,14
JR gc_blb
LB4_8B7C:
LD DE,gc_spbt
LD C,48
gc_blb:
PUSH AF
CALL zacc_set4
LD B,232
gc_bl1:
LD L,B
LD H,HIGH zrl
LD A,(HL)
ADD A,C
INC H
LD H,(HL)
@S3
LD L,A
LD A,(DE)
INC DE
XOR (HL)
LD (HL),A
INC L
LD A,(DE)
INC DE
XOR (HL)
LD (HL),A
INC B
BIT 3,B
JR NZ,gc_bl1
LD B,0
LD DE,0x00FF
CALL zacc_clr4
POP AF
gc_bl9:
LD A,9
INC A
DEC A
RET
gc_ecbt:
'''+_gcdb([_e[k+j] for k in range(8) for j in (0,8)])+'''gc_spbt:
'''+_gcdb([_s[k+j] for k in range(8) for j in (0,8)])+'''LB4_8BBD:
CALL zacc_set4
PUSH BC
LD HL,gc_msc
LD A,E
OR A
JR Z,gc_mb0
INC HL
INC HL
CP 0x0C
JR Z,gc_mb0
INC HL
INC HL
CP 0x0F
JR Z,gc_mb0
INC HL
INC HL
gc_mb0:
LD E,(HL)
INC HL
LD D,(HL)
LD A,C
ADD A,A
NEG
ADD A,12+0x80
LD L,A
LD H,0x4F+ZS3H
LD BC,gc_msk
gc_mb1:
LD A,(BC)
AND D
LD (HL),A
INC BC
INC L
LD A,(BC)
AND D
LD (HL),A
INC BC
DEC L
LD A,D
LD D,E
LD E,A
LD A,H
ADD A,8
LD H,A
CP 0x77+ZS3H
JR NZ,gc_mb1
CALL zacc_clr4
POP BC
LD DE,0
LD A,9
OR A
RET
gc_msc:
'''+_gcdb([_ms[k+j] for k in range(4) for j in (0,4)])+'''gc_msk:
'''+_gcdb(_mk)+'''LB4_8C49:
CALL zacc_clr4
@C LM_26F1
CALL zacc_set6
LD C,0x40
gc_bo1:
@C LM_2BF2
INC C
LD A,C
CP 0x70
JR NZ,gc_bo1
LB4_8C62:
CALL zacc_set6
LD A,(0x11)
PUSH AF
LD A,15
LD (0x11),A
LD A,1
LD E,A
LD (0x12),A
LD (0x10),A
XOR A
LD (0x4B),A
LD (0x4D),A
LD (0x4A),A
DEC A
LD C,A
LD (0x4C),A
@C LB4_825D
LD A,2
LD (0x4A),A
LD (0x4C),A
@C gc_bos2
@C gc_bos2
LD A,(0x11)
LD (0x4000+ZS3A),A
LD (0x403F+ZS3A),A
POP AF
LD (0x11),A
CALL zacc_clr6
JP gc_bl9
gc_bos2:
@C gc_bos1
gc_bos1:
XOR A
LD (0x4B),A
LD A,0xBF
LD (0x4D),A
LD HL,0x4A
DEC (HL)
LD L,0x4C
DEC (HL)
@J LB4_825D
LB4_8CB3:
XOR A
LD (0x087C),A
LD (0x087D),A
DEC A
LD (LM_74C4),A
@C gb80
LD A,20
LD (0x12),A
@C LM_2B17
@C LM_290A
CALL zacc_set6''')
_O('B4',0x8CF2,0x8CFA,'''CALL zacc_clr6
LD A,0
INC A
DEC A
RET''')

# ---- B4 PLUT / PU1 / PU2 / PUS1, LQ, LOOK1, SIGHT (+ sightcol), TT66 / TTX66K (B901-BA44).  PLUT: rear view by a
# list of the sign bytes; side views by one swap-and-sign routine (gc_pus); exits X = 0 (rear) or as the 6502's last
# PUS1 (X, Y = 21).  LOOK1's DOVDU19 store (VNT3+1) is gone (R6: VNT3 is dead, NOTES "Cold code R5"); A = 0 kept for TT66.  TT66 keeps A = 0 at ee3 and X = 0 at exit.
# gc_pu3 calls gc_pus by plain CALL: gc_pus takes H = 0 (LD HL,&A2) and D from it (farcheck --all, near calls into
# fixed code: an @C made far by a layout would pass HL = the target)
# (R6) SIGHT is only reached with QQ11 = 0 (both LOOK1 paths call TT66 with A = 0 first) and GFORCE = 0 (non-zero only
# inside HFS1), so H_SIGHT always records the sights and drops SIGHT's frame: the 6502's own drawing after it (COL from
# sightcol, QQ19+2 = 20, the two TT15 calls) never runs and is gone; QQ19 / QQ19+1 are still set (live in the gate's
# masks), H_SIGHT sets QQ19+2 = 10 itself.  The RET after the hook is only a fallback.
refs['M'].add(0x2B0B)
_O('B4',0xB901,0xBA44,'''LD HL,0x0877
LD C,(HL)
INC C
DEC C
RET Z
DEC C
JR NZ,gc_pu2
LD HL,gc_put
gc_pu1:
LD A,(HL)
OR A
JR Z,gc_pu8
LD C,A
LD A,(BC)
XOR 0x80
LD (BC),A
INC HL
JR gc_pu1
gc_pu8:
LD C,A
RET
gc_put:
DB 0x9E,0xA4,0xA6,0xAA,0xAC,0xB0,0xB2,0xB6,0
gc_pu2:
XOR A
BIT 1,C
JR Z,gc_pu3
LD A,0x80
gc_pu3:
LD (0x92),A
XOR 0x80
LD (0x91),A
LD A,(0x9C)
LD HL,0xA2
LD C,(HL)
LD (HL),A
LD A,C
LD (0x9C),A
LD A,0x9D
LD C,6
CALL gc_pus
LD A,0xA5
LD C,4
CALL gc_pus
LD A,0xAB
CALL gc_pus
LD A,0xB1
CALL gc_pus
LD C,A
LD E,21
RET
gc_pus:
LD L,A
ADD A,C
LD E,A
LD A,(DE)
LD B,(HL)
LD (HL),A
LD A,B
LD (DE),A
INC L
INC E
LD B,(HL)
LD A,(0x92)
EX DE,HL
XOR (HL)
EX DE,HL
LD (HL),A
LD A,(0x91)
XOR B
LD (DE),A
LD B,0
RET
LB4_B989:
LD HL,0x0877
LD (HL),C
@C LB4_B9FB
@C LB4_B9BF
@C gc_lqh
@J LB4_9998
gc_lqh:
LD A,(0x0C5E)
INC A
DEC A
RET P
@J LM_3603
LB4_B99D:
LD A,0
LD HL,0x81
LD E,(HL)
INC E
DEC E
JR NZ,LB4_B989
LD HL,0x0877
LD A,C
CP (HL)
CCF
LD A,0
RET Z
LD (HL),C
@C LB4_B9FB
@C LM_38BC
@C gc_lqh
@C LB4_99C2
LB4_B9BF:
EX AF,AF'
LD A,(0x0877)
LD E,A
LD HL,0x0C44
ADD HL,DE
LD L,(HL)
EX AF,AF'
LD A,L
INC A
DEC A
RET Z
LD HL,0x4880
LD (0x6D),HL
@C LM_291C
RET
LB4_B9FB:
LD (0x81),A
@C LB4_8C49
@C LB7c_8201
LD A,0
LD (0x5D),A
@C gb80
LD (LM_74C4),A
@C LB4_99F7
LD (0x0875),A
LD HL,0x087C
LD (HL),A
INC L
LD (HL),A
LD HL,0x45
LD C,(HL)
INC C
DEC C
JR Z,gc_t6a
@C LB4_96A0
gc_t6a:
LD A,(0x81)
INC A
DEC A
JR NZ,gc_t66
LD HL,0xFF0B
LD (0x10),HL
LD A,(0x0877)
SET 5,A
SET 6,A
@C LB4_9747
@C LM_2088
LD A,175
@C LB4_9747
gc_t66:
LD HL,0x13
LD C,0
LD (HL),C
RET''')

# ---- small B4 pieces between hand-written ranges
# LL9's tail before LL48 (AE99-AEB0, 0.11/iter): XX20 = (XX0)+8, V = XX0+20, CNT = 0, Y = 0 (the 6502's A and carry
# are dead: 50_b4's AEB0 block starts with loads)
_O('B4',0xAE99,0xAEB0,'''LD HL,(0x36)
LD E,LOW(8)
ADD HL,DE
LD A,(HL)
LD (0x8E),A
LD E,12
ADD HL,DE
LD (0x3A),HL
LD E,D
XOR A
LD (0x8A),A''')
# EE51's caller tail (AB92-ABBD): XX1+31, (INF)+28/+30, EE51 with Y = 30, the explosion cloud's (XX19) bytes 1..6
_O('B4',0xAB92,0xABBD,'''PUSH AF
LD HL,0xBB
OR (HL)
AND 0x3F
LD (HL),A
XOR A
LD HL,(0x38)
LD DE,28
ADD HL,DE
LD (HL),A
INC HL
INC HL
LD (HL),A
POP AF
@C LB4_ABD0
EX AF,AF'
LD HL,(0xBD)
INC HL
LD (HL),18
LD HL,(0x36)
LD E,LOW(7)
ADD HL,DE
LD A,(HL)
LD HL,(0xBD)
INC HL
INC HL
LD (HL),A
LD E,2
EX AF,AF'
gc_e55:
INC E
@C LB4_A03B
LD HL,(0xBD)
ADD HL,DE
LD (HL),A
LD A,E
CP 6
CCF
JR NZ,gc_e55''')
# SHPPT / SHPPT2 / nono (A7BF-A7E1)
_O('B4',0xA7BF,0xA7E1,'''@C LB4_9C56
LD HL,0x15
OR (HL)
JR NZ,gc_nono
LD A,(0x22)
CP 0xBE
JR NC,gc_nono
LB4_A7CC:
@C LM_2725
LD HL,0xBB
SET 3,(HL)
@J LB4_B597
gc_nono:
LD L,LOW(0xBB)
RES 3,(HL)
@J LB4_B597''')
# LL9F / LL9B (A8E6-A8F8)
_O('B4',0xA8E6,0xA8F8,'''@C LB4_AB77
@J LM_27E7
LB4_A8EC:
LD HL,0x81
LD A,(HL)
PUSH AF
LD (HL),0
@C LB4_A8E6
POP HL
LD A,H
LD (0x81),A
RET''')
# ls_fix (BC05-BC16)
refs['M'].add(0x22C5); refs['M'].add(0x22C7)
_O('B4',0xBC05,0xBC16,'''LD HL,LB4_BE4A
LD (HL),0
LD HL,0x1818
LD (LM_22C5),HL
LD A,0xE8
LD (LM_22C7),A
RET''')
# DKS5's tail and ZEKTRAN (BB5F-BB71): X = A = 0 at ZEKTRAN's exit, Z set
_O('B4',0xBB5F,0xBB71,'''EI
LD A,C
INC A
DEC A
RET
LB4_BB67:
LD A,0
LD HL,0xC3
LD B,17
gc_zek:
LD (HL),A
INC L
DJNZ gc_zek
LD C,A
INC C
DEC C
RET''')
# ECMOF / SFRMIS / EXNO2 / EXNO3 / EXNO (BB80-BBC3)
refs['HZ'].add(0xC063); refs['HZ'].add(0xC084)
_O('B4',0xBB80,0xBBC3,'''LD A,0
LD (0x46),A
LD (0x0872),A
@J LB4_8B61
LB4_BB8A:
LD C,1
@C LM_7AD2
RET NC
LD A,120
@C LB4_A5DC
LD E,8
@J LM_29C3
LB4_BB9C:
LD HL,LHZ_C063-1
ADD HL,BC
LD A,(0x0C66)
ADD A,(HL)
LD (0x0C66),A
EX AF,AF'
LD HL,LHZ_C084-1
ADD HL,BC
EX AF,AF'
LD A,(0x0C7B)
ADC A,(HL)
LD (0x0C7B),A
JR NC,LB4_BBB9
LD HL,0x0C7C
INC (HL)
LD A,101
@C LB4_A5DC
LB4_BBB9:
LD E,4
@J LM_29C3
LB4_BBBE:
LD E,6
@J LM_29C3''')

# ---- B7 pf_beach / pf_gc / pf_one / pf_craters / pf_size + pfs_c (B997-BA01, 0.47-0.59/iter): one shared
# "pcc = A, pcneg = 0, JMP pc_circ" tail; QQ2+4 >> 5 by RLCA x3.
_pf=_gcb('B7',0xB9FD,4)
refs['B7'].add(0xB5AD)
_O('B7',0xB997,0xBA01,'''LD C,15
CALL LB7_B99E
LD C,21
LB7_B99E:
XOR A
LB7_B9A0:
PUSH AF
LD E,0
LD A,E
@C LB7_BA01
POP AF
gc_pfo:
LD L,A
LD H,0
LD (LB7_B5AD),HL
@J LB7_A500
LB7_B9B1:
LD C,15
LD A,222
@C LB7_B9A0
LD A,(0x0C9E)
AND 3
RET Z
PUSH AF
LD A,(0x0C9E)
RRCA
RRCA
AND 7
LD C,9
LD E,21
@C LB7_BA01
LD A,(0x0C9F)
CALL LB7_B9ED
POP AF
CP 2
RET NZ
LD A,(0x0C9E)
RLCA
RLCA
RLCA
AND 7
LD C,21
LD E,15
@C LB7_BA01
LD A,(0x0C9F)
RRCA
RRCA
LB7_B9ED:
AND 3
LD C,A
LD HL,gc_pfs
ADD HL,BC
LD A,(HL)
JR gc_pfo
gc_pfs:
'''+_gcdb(_pf))

# ---- B7 k_pre / k_settle / zone (Meridian's row-cache pre-pass, B605-B7F8): written for size.  The 6502's SMC
# operands become five words: gc_kta / gc_ktb (r_ta / r_tb, or swapped, per k_tab), gc_kdl / gc_kdr (k_setbuf7 in M
# writes their high bytes through the OB7_ names, three and four of them aliased to one word each) and gc_krow (the
# CPC screen row: the span bytes go straight into it, not BBC-layout k_pa/k_pb through zxl).  k_xl, k_xr, k_w, k_v,
# k_dl and the mask bytes stay in their zero-page homes; k_y, k_t, k_ce, k_pa/k_pb are not written.  Exit A/X dead
# (T_KPRE reloads X).
refs['M'].add(0x22CC); refs['M'].add(0x22CD); refs['B7'].add(0xB7F8); refs['B7'].add(0xB7FC)
_O('B7',0xB605,0xB7F8,'''LD HL,0x1135
LD DE,0x0F00
CP 0x35
JR Z,gk_t1
EX DE,HL
gk_t1:
LD (gc_kta),HL
LD (gc_ktb),DE
LD HL,(0x06)
LD (0x24),HL
LD HL,(0x0FC9)
LD (0x26),HL
LD A,(0x0FCD)
LD (gk_kye+1),A
LD A,(0x0FCB)
LD E,A
LD D,0
gk_row:
LD HL,(gc_kta)
ADD HL,DE
LD A,(HL)
LD HL,(gc_ktb)
ADD HL,DE
CP (HL)
JR NC,gk_next
LD H,0x1C
LD L,E
LD C,(HL)
BIT 7,C
JR NZ,gk_pend
LD HL,(gc_kdl)
ADD HL,DE
CP (HL)
JR Z,gk_c1
JR NC,gk_kill0
gk_c1:
LD (0x21),A
LD HL,(gc_ktb)
ADD HL,DE
LD A,(HL)
DEC A
LD HL,(gc_kdr)
ADD HL,DE
CP (HL)
JR C,gk_kill
LD HL,0x21
SUB (HL)
CP 39
JR C,gk_kill
@C gc_kw
OR A
JR Z,gk_kill
LD H,0x1C
LD L,E
LD A,(LM_22CC)
OR (HL)
LD (HL),A
gk_next:
INC E
LD A,E
gk_kye:
CP 0
JR C,gk_row
SCF
RET
gk_kill0:
INC C
DEC C
JR Z,gk_next
LD A,C
JR gk_k1
gk_kill:
LD H,0x1C
LD L,E
LD A,(HL)
OR A
JR Z,gk_next
gk_k1:
LD HL,LM_22CD
AND (HL)
LD H,0x1C
LD L,E
LD (HL),A
JR gk_next
gk_pend:
@C gk_settle
JR gk_next
gc_kw:
LD A,E
AND 3
ADD A,0x24
LD L,A
LD H,0
LD A,(HL)
RET
gk_ztt:
LD HL,(gc_kta)
ADD HL,DE
LD (HL),A
LD HL,(gc_ktb)
ADD HL,DE
LD (HL),A
RET
gk_settle:
LD (0x21),A
LD HL,(gc_ktb)
ADD HL,DE
LD A,(HL)
DEC A
LD (0x22),A
@C gc_kw
LD (0x23),A
LD L,E
LD H,HIGH zrl
LD A,(HL)
INC H
LD H,(HL)
LD L,A
LD (gc_krow),HL
LD HL,(gc_kdl)
ADD HL,DE
LD A,(HL)
LD (0x10),A
RRCA
RRCA
AND 63
INC A
CP 32
JR NZ,gk_v0
INC A
gk_v0:
AND 63
LD HL,(gc_krow)
ADD A,L
LD C,A
LD B,H
@C gk_rd
LD B,0
LD (0x1D),A
LD A,(0x10)
LD HL,0x21
CP (HL)
JR NZ,gk_full
LD HL,(gc_kdr)
ADD HL,DE
LD A,(HL)
LD HL,0x22
CP (HL)
JR NZ,gk_full
LD A,(0x23)
LD L,LOW(0x1D)
CP (HL)
JR NZ,gk_full
XOR A
@C gk_ztt
LD H,0x1C
LD L,E
LD A,(HL)
AND 0x7F
LD HL,LM_22CC
OR (HL)
gk_st:
LD H,0x1C
LD L,E
LD (HL),A
RET
gk_full:
LD A,(0x21)
AND 3
LD C,A
LD HL,LB7_B7F8
ADD HL,BC
LD A,(HL)
LD (0x11),A
LD A,(0x21)
RRCA
RRCA
AND 63
LD (0x13),A
LD A,(0x22)
AND 3
LD C,A
LD HL,LB7_B7FC
ADD HL,BC
LD A,(HL)
LD (0x12),A
LD A,(0x22)
RRCA
RRCA
AND 63
LD (0x14),A
LD A,(0x10)
LD HL,0x21
CP (HL)
JR Z,gk_z2
LD C,(HL)
JR NC,gk_z1
LD C,A
LD A,(HL)
gk_z1:
DEC A
@C gk_zone
gk_z2:
LD HL,(gc_kdr)
ADD HL,DE
LD A,(HL)
LD HL,0x22
CP (HL)
JR Z,gk_z3
JR NC,gk_z2a
INC A
LD C,A
LD A,(HL)
JR gk_z2b
gk_z2a:
LD C,(HL)
INC C
gk_z2b:
@C gk_zone
gk_z3:
LD A,(0x21)
LD HL,(gc_kdl)
ADD HL,DE
LD (HL),A
LD A,(0x22)
LD HL,(gc_kdr)
ADD HL,DE
LD (HL),A
LD A,(0x1D)
LD HL,0x23
CP (HL)
JR NZ,gk_rec
XOR A
@C gk_ztt
gk_rec:
LD H,0x1C
LD L,E
LD A,(HL)
AND 0x7F
LD HL,LM_22CD
AND (HL)
LD H,0x1C
LD L,E
LD (HL),A
LD C,A
LD A,(0x22)
LD HL,0x21
SUB (HL)
CP 39
RET C
LD A,(0x23)
OR A
RET Z
LD A,(LM_22CC)
OR C
JP gk_st
gk_zone:
RRCA
RRCA
AND 63
LD B,A
LD A,C
RRCA
RRCA
AND 63
LD C,A
gk_zl:
LD HL,0x13
LD A,C
CP (HL)
LD D,0
JR C,gk_zw
INC L
CP (HL)
JR Z,gk_ze
JR NC,gk_zw
LD D,0xFF
gk_zm:
LD L,0x13
LD A,C
CP (HL)
JR NZ,gk_zr
LD A,(0x11)
AND D
LD D,A
gk_zr:
LD A,(0x23)
AND D
LD D,A
gk_zw:
LD HL,(gc_krow)
LD A,L
ADD A,C
LD L,A
LD A,C
OR A
JR NZ,gk_zw1
LD A,(HL)
AND 0xCC
OR D
LD D,A
JR gk_zw2
gk_zw1:
CP 63
JR NZ,gk_zw2
LD A,(HL)
AND 0x33
OR D
LD D,A
gk_zw2:
LD (HL),D
LD A,C
INC C
CP B
JR C,gk_zl
LD B,0
LD D,0
RET
gk_ze:
LD A,(0x12)
LD D,A
JR gk_zm
gc_kta:
DW 0x1135
gc_ktb:
DW 0x0F00
gc_krow:
DW 0
gc_kdl:
OB7_B671:
OB7_B6DD:
OB7_B76F:
DW 0x11F5
gc_kdr:
OB7_B67E:
OB7_B700:
OB7_B752:
OB7_B774:
DW 0x12B5
; (wr9) the kept row's screen byte (BC = its address) for gk_settle: its one back-buffer read, in gk_zone's piece
gk_rd:
LD A,(BC)
RET''')
