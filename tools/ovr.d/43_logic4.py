# Main loop part 2 (round 3, label prefix nz).
#
# ---- M% up to the keys: RAND = K%, cntr (centre JSTX twice, JSTY once) inline with its condition (auto <> 0 or
# DAMP = 0) tested once into D, then the roll and pitch (moved here from 40_logic.py). cntr leaves the carry
# alone, and so does the inline version (BIT, INC/DEC), so the pitch's ADC #4 still takes the roll's carry.
refs['M'].add(0x2F16)
# Rewritten (grind5): the carry is dead until the roll's LSR, so the cntr condition uses OR A; JSTX is centred
# twice in one step on d = JSTX - 128 (|d| <= 2 -> 0, else d -/+ 2), JSTY once; d and e = JSTY' - 128 are the 6502's
# Y values (X EOR &80). ALP2/ALP2+1 and BET2/BET2+1 as one 16-bit store per sign; the pitch's ADC #4 takes the
# roll's carry (LD, CPL, BIT, SET keep it). Exit as the 6502: X = JSTY, Y = e, carry from the last CMP/LSR.
O('M',0x2FCF,0x3028,'''LD A,(1024)
LD (2),A
LD HL,193
LD A,(0x0871)
OR A
JR NZ,nzh_on
LD A,(LM_2F16)
OR A
JR Z,nzh_on
LD A,(HL)
XOR 128
LD D,A
INC L
LD A,(HL)
LD C,A
XOR 128
LD E,A
JR nzh_r
nzh_on:
LD A,(HL)
SUB 128
JR Z,nzh_x
JP M,nzh_xn
SUB 2
JR NC,nzh_x
XOR A
JR nzh_x
nzh_xn:
ADD A,2
JP M,nzh_x
XOR A
nzh_x:
LD D,A
XOR 128
LD (HL),A
INC L
LD A,(HL)
SUB 128
JR Z,nzh_y
JP M,nzh_yn
DEC A
JR nzh_y
nzh_yn:
INC A
nzh_y:
LD E,A
XOR 128
LD (HL),A
LD C,A
nzh_r:
LD A,D
OR A
JP M,nzh_rn
LD HL,0x8000
LD (72),HL
SRL A
SRL A
CP 8
JR NC,nzh_r1
SRL A
JR nzh_r2
nzh_r1:
SCF
nzh_r2:
LD (71),A
LD (134),A
JR nzh_p
nzh_rn:
LD HL,0x0080
LD (72),HL
NEG
SRL A
SRL A
CP 8
JR NC,nzh_r3
SRL A
JR nzh_r4
nzh_r3:
SCF
nzh_r4:
LD (71),A
SET 7,A
LD (134),A
nzh_p:
LD D,0
LD A,E
BIT 7,E
JR Z,nzh_pp
CPL
ADC A,4
SRL A
SRL A
SRL A
SRL A
CP 3
JR NC,nzh_p1
SRL A
JR nzh_p2
nzh_p1:
SCF
nzh_p2:
LD (67),A
LD (66),A
LD HL,0x8000
LD (115),HL
JP LM_3028
nzh_pp:
ADC A,4
SRL A
SRL A
SRL A
SRL A
CP 3
JR NC,nzh_p3
SRL A
JR nzh_p4
nzh_p3:
SCF
nzh_p4:
LD (67),A
SET 7,A
LD (66),A
LD HL,0x0080
LD (115),HL''')
# ---- M% after the roll/pitch: the speed and flight keys, DELT4, the laser (M:3027 to MA3). One unit, so no
# far jump at noescp. The 6502 carry is kept in the Z80 carry throughout (the callees may read it): zero tests
# are INC/DEC, CMP results get a CCF, AND with memory runs only when the key byte is non-zero and keeps the
# carry, and the laser's AND #&FA is two RES. X (C) and Y (E) change only where the 6502 loads them.
refs['M'].add(0x2F1F)
def _nzand(a,skip,far=False,keepc=True):
    # A (non-zero) AND (a), carry kept; Z from the result (keepc=False: the carry is dead after, z80flow liveness)
    if not keepc: return f'''LD HL,{a}
AND (HL)
{('@J Z '+skip) if far else ('JR Z,'+skip)}'''
    return f'''LD HL,{a}
LD L,(HL)
PUSH AF
AND L
LD L,A
POP AF
LD A,L
INC A
DEC A
{('@J Z '+skip) if far else ('JR Z,'+skip)}'''
O('M',0x3028,0x3111,f'''LD A,(LM_2F1F)
INC A
DEC A
JR Z,nzbs2
LD A,(0x0CA9)
SRL A
SRL A
CP 40
CCF
JR NC,nzd1
LD A,40
nzd1:
LD (117),A
INC A
DEC A
JR NZ,nzma4
nzbs2:
LD HL,196
LD A,(HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
LD L,202
OR (HL)
LD L,204
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
LD L,210
OR (HL)
INC L
OR (HL)
JP Z,nzma68
LD A,(206)
INC A
DEC A
JR Z,nzma17
LD A,(117)
CP 40
CCF
JR C,nzma17
INC A
LD (117),A
nzma17:
LD A,(210)
INC A
DEC A
JR Z,nzma4
LD HL,117
DEC (HL)
JR NZ,nzma4
INC (HL)
nzma4:
LD A,(198)
INC A
DEC A
JR Z,nzma20
{_nzand('0x0C67','nzma20')}
LD E,0x0C
@C LB4_9C43
@C LM_296C
LD A,0
LD (0x0876),A
nzma20:
LD A,(91)
INC A
DEC A
JP P,nzma25
LD A,(197)
INC A
DEC A
JR Z,nzma25
LD HL,0x0C67
LD C,(HL)
INC C
DEC C
JR Z,nzma25
LD (0x0876),A
LD E,0x0F
@C LB4_8BBD
nzma25:
LD A,(207)
INC A
DEC A
JR Z,nzma24
LD A,(91)
INC A
DEC A
@J M LM_30C7
@C LM_7A70
nzma24:
LD A,(205)
INC A
DEC A
JR Z,nzma76
LD A,(0x0C5E)
INC A
DEC A
JP M,nzma76
LD HL,0x0C5E
SLA (HL)
JR Z,nzma76
@C LM_3647
nzma76:
LD A,(199)
INC A
DEC A
JR Z,nzma78
LD A,0
LD (0x0871),A
nzma78:
LD A,(211)
INC A
DEC A
@J Z LM_30AF
{_nzand('0x0C62','LM_30AF',True)}
LD A,(0x0873)
INC A
DEC A
@J NZ LM_30AF
@J  LM_759E
LM_30AF:
LD A,(202)
INC A
DEC A
JR Z,nzw1
@C LB4_A43B
nzw1:
LD A,(196)
INC A
DEC A
JR Z,nzma64
{_nzand('0x0C5C','nzma64')}
LD A,(70)
INC A
DEC A
JR NZ,nzma64
LD HL,0x0872
DEC (HL)
@C LB4_8B5D
nzma64:
LM_30C7:
LD A,(204)
INC A
DEC A
JR Z,nzma68
{_nzand('0x0C60','nzma68',keepc=False)}
LD (0x0871),A
nzma68:
LD A,(117)
RRCA
RRCA
LD L,A
AND 63
LD H,A
XOR L
LD L,A
LD (118),HL
XOR A
LD (90),A
LD A,(0x0878)
OR A
JR NZ,nzma3
LD A,(200)
OR A
JR Z,nzma3
LD A,(0x0879)
CP 242
CCF
JR C,nzma3
LD A,(0x0877)
LD C,A
ADD A,0x44
LD L,A
LD H,0x0C
LD A,(HL)
INC A
DEC A
JR Z,nzma3
PUSH AF
AND 0x7F
LD (90),A
LD (0x0875),A
@C LM_29BC
@C LB4_95BF
POP HL
LD A,H
BIT 7,A
JR Z,nzma1
LD A,0
nzma1:
RES 0,A
RES 2,A
LD (0x0878),A
nzma3:''')

# ---- Bank trampolines (tback, T_*): the BBC's STA tA / LDA tA around the ROMSEL write becomes LD L,A / LD A,L
# (tA is dead: every user stores it first), and BIT KMODE is a plain load and BIT 7 (no zbit). tback leaves
# N and Z from A as LDA tA does. The KMODE paths, which call tk_y / tk_line (they change A), keep A in tA.
refs['M'].add(0x22D3); refs['M'].add(0x22CB)
O('M',0x22D4,0x22E2,'''LD L,A
LD A,6
LD (244),A
LD A,L
INC A
DEC A
RET''')
def _nztr(a,b,bank,calls):
    O('M',a,b,f'''LD L,A
LD A,{bank}
LD (244),A
LD A,L
'''+''.join(f'@C {c}\n' for c in calls)+'@J  LM_22D4')
_nztr(0x22E2,0x22F5,5,['LB5_9660'])
_nztr(0x22F5,0x230B,5,['LB5_99E1','LB5d_8F22'])
# (T_STARERASE and T_DISCROWS, 230B-2331, have no caller in the port: 99_dead.py)
_nztr(0x23A7,0x23BA,0x85,['LA_81C8'])
_nztr(0x2440,0x2453,5,['LB5_B866'])
def _nztk(a,b,bank,tk,call):
    t_=f'nzk{a:04X}'
    O('M',a,b,f'''LD L,A
LD A,{bank}
LD (244),A
LD A,(LM_22CB)
BIT 7,A
LD A,L
JR Z,{t_}
LD (LM_22D3),A
@C {tk}
LD A,(LM_22D3)
{t_}:
@C {call}
@J  LM_22D4''')
_nztk(0x2331,0x234C,5,'LM_2468','LB5_B0C0')
_nztk(0x237F,0x239A,5,'LM_2468','LB5_B2C0')

# ---- MA8 tail (after LL9): INWK+35 -> (INF),35, then NEWB bit 7 -> KS1S, INWK+31 bit 7 clear -> MAC1.
# IX = INF (no ADD, so the 6502 carry survives without the AF' swaps); BIT 7,(HL) for the NEWB test.
# INWK+31 bit 7 clear (always but for the kill bookkeeping at M:32A0): MAC1 + MA27 follow in line (a copy of the
# M:32CC override below, which stays for M:32A2's entry), A = INWK+31 kept for MA27 on the TYPE < 0 path.
O('M',0x3292,0x32A0,'''LD IX,(56)
LD HL,191
LD A,(HL)
LD (IX+35),A
INC L
BIT 7,(HL)
@J NZ LM_32C9
LD L,187
LD A,(HL)
BIT 7,A
JR NZ,nz15r
LD L,133
BIT 7,(HL)
JR NZ,nz15t
LD A,224
LD L,157
CP (HL)
JR C,nz15f
LD L,160
CP (HL)
JR C,nz15f
LD L,163
CP (HL)
CCF
@J NC LM_32C9
LD A,(187)
nz15t:
LD (IX+31),A
LD E,31
LD L,125
INC (HL)
LD C,(HL)
EX AF,AF'
LD A,C
@J zm1_c
nz15f:
@J LM_32C9
nz15r:
@J LM_32A0''')

# ---- MA8 TYPE/FAROF test + INWK+31 -> (INF),31 + XSAV+1 -> MAL1.  Entered only from the override above
# (JP P / LM_32A2 JR Z), so IX = INF (LD IX,(56) above; nothing in between or FAROF touches IX; far thunks keep
# IX).  Not H = 0: LM_32A0's entry is an @J (nz15r) and so is its jump here, either of which a layout can make far
# (HL = the target address): LD HL,133, not LD L,133 (tools/farcheck.py --all).  No ADD HL,DE so the 6502 carry needs
# no AF' swaps.
# FAROF (B4 &A331) in line: 224 >= INWK+1, +4 and +7, else KS1S (where nothing is live); MA27 reads the
# 6502 carry, which FAROF's last CMP leaves set on the way there.
O('M',0x32CC,0x32E1,'''LD HL,133
BIT 7,(HL)
JR NZ,MA27_32D4
LD A,224
LD L,157
CP (HL)
JR C,nzfar
LD L,160
CP (HL)
JR C,nzfar
LD L,163
CP (HL)
CCF
@J NC LM_32C9
MA27_32D4:
LD E,31
LD A,(187)
LD (IX+31),A
LD L,125
LD C,(HL)
INC C
@J LM_3113
nzfar:
@J LM_32C9''')

# ---- MA26's JSR HITCH: HITCH starts CLC : LDA INWK+8 : BNE HI1 (RTS), so z_sign <> 0 (nearly every object) is
# tested here: A = INWK+8, carry clear (OR A), straight to MA8's LL9 as the BCC would.
O('M',0x3226,0x3229,'''LD A,(164)
OR A
@J NZ LM_328F
@C LM_7A09''')
