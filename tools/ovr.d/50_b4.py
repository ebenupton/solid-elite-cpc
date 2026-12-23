# Native Z80 for map B4: ship movement (MVEIT), ship drawing (LL9 and helpers), dust, dials.
# Exec'd with x6z's globals by link.py.  Local labels are prefixed bz.
#
# Conventions inside these routines: the multiplies run in the shadow set (EXX) with q in C'; QSL/QSH are the
# quarter-square tables at LM_7000 (QS(n) = n*n/4, n = 0..511, lo bytes at +0, hi at +&200).
# The 6502 temporaries (P, Q, R, S, T, T1, K2 ...) are stored with the values the 6502 leaves, because the gate
# compares zero page at every main-loop iteration.
for _a in (0x9100,0x9200,0x9300): refs['B4'].add(_a)
refs['M'].add(0x7000)
_bzn=[0]
def _u(s):
    _bzn[0]+=1; return f'bz{s}{_bzn[0]}'

def m8(lo_store):
    """A = a, C = q (current register set) -> A = hi(a*q), lo passed to lo_store with carry live. Uses DE, HL."""
    l=_u('m')
    return f'''LD E,A
SUB C
JR NC,{l}
NEG
{l}:
LD L,A
LD A,E
ADD A,C
LD E,A
LD A,HIGH(LM_7000)
ADC A,0
LD D,A
LD H,HIGH(LM_7000)
LD A,(DE)
SUB (HL)
{lo_store}
INC H
INC H
INC D
INC D
LD A,(DE)
SBC A,(HL)'''

def mu16(ahi,alo):
    """MLTU2 in the shadow set (C = q): (P+2 P+1 P) = (ahi alo) * q; stores 12,13,14. Uses B, DE, HL, IYH."""
    return f'''LD A,({ahi})
{m8('LD B,A')}
LD IYH,A
LD A,({alo})
{m8('')}
ADD A,B
LD (13),A
LD A,IYH
ADC A,0
LD (14),A'''

# ---------------- MVEIT .. MVT6 (B179-B416); MV40 stays compiled and rejoins at MV45 ----------------
_fml=''; _fmx=''
for _i,(_nose,_co) in enumerate(((166,0x9C),(168,0x9F),(170,0xA2))):
    _s=_u('fs'); _x=_u('fx'); _n=_u('fn'); _r=_u('fr')
    _fml+=f'''LD A,({_nose})
LD C,A
AND 0x7F
JR Z,{_s}
XOR C
LD B,A
XOR C
EXX
LD L,A
LD H,HIGH(LB4_9200)
LD A,(HL)
ADD A,C
DEC H
LD A,(HL)
ADC A,B
JR NC,{_x}
LD L,A
INC H
INC H
LD A,(HL)
EXX
LD D,A
LD HL,{_co+2}
LD A,B
XOR (HL)
LD L,{_co}
JP M,{_n}
LD A,(HL)
ADD A,D
LD (HL),A
CALL C,g4s_mt1c
{_r}:
'''
    # (speed) MVT1 in line (bzmt1's same-sign path; the other sign out of line, back by JP): no CALL/RET, the low
    # byte's address made by LD L (5 NOPs a same-sign step, 2 the other, ~4.4 steps an iteration)
    _fmx+=f'''{_n}:
LD A,(HL)
SUB D
LD (HL),A
CALL C,g4s_mtnc
JP {_r}
'''
    if _i<2:
        _fmx+=f'''{_x}:
EXX
JR {_s}
'''
        _fml+=f'{_s}:\n'
    else:
        _fml+=f'''JR {_s}
{_fmx}{_x}:
EXX
{_s}:
'''

_cv5n=[0]
def _cv5l(t):
    _cv5n[0]+=1; return f'czCV{t}{_cv5n[0]}'
def _cv5sr(hi,lo,pl=False):   # (hi lo) raw -= |hi| >> 1 (planet: >> 3) (never borrows through the sign)
    q=_cv5l('r')
    sh='AND 0x78\nRRCA\nRRCA\nRRCA' if pl else 'AND 0x7E\nRRCA'
    return f"""LD A,{hi}
{sh}
CPL
SCF
ADC A,{lo}
LD {lo},A
JR C,{q}
DEC {hi}
{q}:
"""
def _cv5sh4(hi,lo,pl=False):   # HL = |hi lo| >> 4 (planet: >> 5)
    if pl: return f"""LD A,{lo}
XOR {hi}
AND 0xE0
XOR {hi}
RLCA
RLCA
RLCA
LD L,A
LD A,{hi}
RLCA
RLCA
RLCA
AND 3
LD H,A
"""
    return f"""LD A,{lo}
XOR {hi}
AND 0xF0
XOR {hi}
RRCA
RRCA
RRCA
RRCA
LD L,A
LD A,{hi}
RRCA
RRCA
RRCA
RRCA
AND 7
LD H,A
"""
def _cv5sub(sgn):   # base raw HL (its sign from sgn: a register, or 'AF' = saved in A') minus magnitude DE
    # (size) Where the 6502's MVS5 takes its rare path (|base| - |term| < 256: mvs5r/mvs5sm redo the sum with ADD)
    # ADD leaves T = the term's sign: not made, T is dead (LL9 rewrites it in flight; with QQ11 <> 0 every cov
    # session's live masks have it dead at every snapshot)
    n=_cv5l('n'); z=_cv5l('z')
    ga="EX AF,AF'" if sgn=='AF' else f'LD A,{sgn}\nAND 0x80'
    return f"""RES 7,H
OR A
SBC HL,DE
JR C,{n}
JR Z,{n}
{ga}
OR H
JR {z}
{n}:
CALL czCVneg{'A' if sgn=='AF' else sgn}
{z}:
LD H,A
"""
# the rare negative-result tails of _cv5sub, shared by every inline MVS5 copy (0.2/iter: +8 NOPs a call)
def _cv5neg():
    t=''
    for sgn in ('B','AF'):
        gb="EX AF,AF'" if sgn=='AF' else f'LD A,{sgn}\nAND 0x80'
        t+=f"""czCVneg{'A' if sgn=='AF' else sgn}:
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
{gb}
XOR 0x80
OR H
RET
"""
    return t
def _cv5(x,y,last,pl=False):
    # MVS5 inline: x' = x(1-1/512) + y/16 (sign ^ RAT2), y' = y(1-1/512) - x/16 (M's ADD rules, a tie takes
    # the term's sign).  t = (x ^ y ^ RAT2) & &80 = 0: x' is a same-sign add, y' a magnitude subtract; t = &80
    # the reverse.  RAT2 in IXH, a = |x|>>4 in IY.  Only the group's last call, and only for QQ11 <> 0, leaves P/T1/K as the 6502 does.
    t1=_cv5l('t'); e=_cv5l('e')
    lt=f"""LD (12),A
LD A,IXH
XOR D
CPL
AND 0x80
OR IYH
LD (6),A
""" if last else ''
    k='LD (86),HL\n' if last else ''
    # and Q = X, (S R) = (1 - 1/512) * y before the sum (the 6502's second half): in flight LL9 overwrites them, but
    # in the charts and other views (QQ11 <> 0) MLOOP sees them
    q=f'LD A,{x-0x9C}\nLD (0x79),A\n' if last else ''
    rsh='LD (0x7A),HL\n' if last else ''
    rsb='LD (0x7A),BC\n' if last else ''
    return f"""{q}LD DE,({x})
LD BC,({y})
{_cv5sh4('D','E',pl)}PUSH HL
{lt}{_cv5sh4('B','C',pl)}LD A,IXH
XOR D
XOR B
JP M,{t1}
{_cv5sr('D','E',pl)}ADD HL,DE
JR NC,{e}a
SET 7,H
{e}a:
LD ({x}),HL
{k}LD H,B
LD L,C
{_cv5sr('H','L',pl)}{rsh}POP DE
{_cv5sub('B')}LD ({y}),HL
JP {e}
{t1}:
EX DE,HL
LD A,H
AND 0x80
EX AF,AF'
{_cv5sr('H','L',pl)}{_cv5sub('AF')}LD ({x}),HL
{k}{_cv5sr('B','C',pl)}{rsb}POP HL
ADD HL,BC
JR NC,{e}b
SET 7,H
{e}b:
LD ({y}),HL
{e}:
"""
# (size) the inline pairs by two subroutines (ships' yaw group, planets) instead of nine inline copies: DE = x,
# BC = y, RAT2's sign in IXH -> x' in DE, y' in HL; uses A, A', HL.  ~+10 NOPs a pair (CALL/RET), ~200 bytes
# less a copy.  |x|>>4 is kept on the stack (PUSH HL), and x' takes its place there (EX (SP),HL) until the RET.
def _cv5s(pl):
    # (speed, parity round) written out, not cut from _cv5: |x|>>4 is PUSHed once and POPped where it is used
    # (BC for the subtract, with y's sign in A'; HL for the add), x' waits in DE (no EX (SP),HL : POP DE: 9-10
    # NOPs a pair less); the rare carry and negative-result tails are out of line (no JR round them), and the
    # t = &80 half ends RET NC.  Exit DE = x', HL = y'; BC, A, A' used.
    n='p' if pl else 's'
    return f"""czcv5{n}:
{_cv5sh4('D','E',pl)}PUSH HL
{_cv5sh4('B','C',pl)}LD A,IXH
XOR D
XOR B
JP M,czcv5{n}t
{_cv5sr('D','E',pl)}ADD HL,DE
JR C,czcv5{n}f
czcv5{n}g:
EX DE,HL
LD H,B
LD L,C
{_cv5sr('H','L',pl)}LD A,B
AND 0x80
EX AF,AF'
POP BC
RES 7,H
OR A
SBC HL,BC
JR C,czcv5{n}n
JR Z,czcv5{n}n
EX AF,AF'
OR H
LD H,A
RET
czcv5{n}f:
SET 7,H
JR czcv5{n}g
czcv5{n}n:
CALL czCVnegA
LD H,A
RET
czcv5{n}t:
EX DE,HL
LD A,H
AND 0x80
EX AF,AF'
{_cv5sr('H','L',pl)}RES 7,H
OR A
SBC HL,DE
JR C,czcv5{n}m
JR Z,czcv5{n}m
EX AF,AF'
OR H
czcv5{n}z:
LD H,A
EX DE,HL
POP HL
{_cv5sr('B','C',pl)}ADD HL,BC
RET NC
SET 7,H
RET
czcv5{n}m:
CALL czCVnegA
JR czcv5{n}z
"""
def _cv5c(x,y,pl):
    return f'LD DE,({x})\nLD BC,({y})\nCALL {"czcv5p" if pl else "czcv5s"}\nLD ({y}),HL\nLD ({x}),DE\n'
def _mvs5(rat,pairs,pl=False,ool=False):
    # pl: a planet (TYPE bit 7), upstream's half steps (b4c11a0/deb6a50): terms /32, shrink >> 11
    # (size) RAT2 (146) is stored only for the out-of-line MVS5 (LM_3E62 reads it); the inline copies take its sign in
    # IXH, and nothing else reads RAT2 before MVEIT writes it again (the gate's and the sessions' dead-store census)
    if pl:
        t=f"""LD A,({rat})
ADD A,A
JR NZ,bzNZp{rat}
JP {{done}}
bzNZp{rat}:
RRA
LD L,A
AND 0x80
LD IXH,A
XOR L
CP 0x7F
LD A,L
SBC A,0
LD ({rat}),A
"""
        for x,y in pairs: t+=_cv5c(0x9C+x,0x9C+y,True)
        return t+'LD B,0\nLD D,0\n'
    t=f"""LD A,({rat})
ADD A,A
JR NZ,bzNZ{rat}
RRA
LD IXH,A
JR {{done}}
bzNZ{rat}:
RRA
LD L,A
AND 0x80
{'LD (146),A' if ool else ''}
LD IXH,A
XOR L
CP 0x7F
LD A,L
SBC A,0
LD ({rat}),A
"""
    # ool (size): all three pairs by the out-of-line MVS5 (ships' pitch group, RAT2 = 186's, 0.04/iter)
    if ool:
        # (size) the three pairs by one loop: X = C and Y = E step by 2 (the pairs are (15,9) (17,11) (19,13))
        assert pairs==((15,9),(17,11),(19,13))
        # (C and E are the caller's X and Y, kept round the loop as round each call)
        return t+f'LD HL,15*256+9\nbzol{rat}:\nCALL bzm5c\nINC H\nINC H\nINC L\nINC L\nLD A,H\nCP 21\nJR NZ,bzol{rat}\n'+'LD B,0\nLD D,0\n'
    # (size) no leftovers (P T1 K Q S R from the last pair): LL9 rewrites them in flight, and with QQ11 <> 0 they are
    # dead as well (every cov session's live masks: dead at every snapshot; nothing reads them before MLOOP)
    for x,y in pairs: t+=_cv5c(0x9C+x,0x9C+y,False)
    return t+'LD B,0\nLD D,0\n'

# SCAN (scanner blip, with ddot inline) drawn straight into the CPC screen; SC/SCH are kept in BBC layout as
# the 6502 leaves them.  COL is left as each 6502 SCAN call leaves it (once TYPE passes: MSBAR reads it); (size) X1/Y1
# are not (dead everywhere: the live masks and the dead-store census); the working copies are at &CC5-&CCD.  Lives in MVEIT's segment (its main caller); LB4_8101 far-jumps here for the others.
# bzcpc: H:L = BBC screen address (L a multiple of 8), A = line -> HL = CPC address.  Uses B (0 after).
refs['B4'].add(0x821D); refs['M'].add(0x37E2)
_NSCAN=True
# (size) the dashboard dot tables dt0E/dt0O/dt1E/dt1O/dtsE/dtsO (B4 &8A85, 6 x 36 bytes of fixed data, indexed
# by 4 * class + (dX1 AND 3)) are each class's colour byte for even / odd lines AND a pixel mask by dX1 AND 3:
# bzdt = m0 (the dot's first byte), m1 (its second), ms (the stick) by k = dX1 AND 3, then (even, odd) colour by
# class.  SCAN: IX = bzdt + k, the colours in C (this line) and D (the next: lines alternate, so they swap each
# line); the stick's two bytes likewise (C, D AND ms), so its lines need no parity test (~-7 NOPs a stick line).
_bzm=((0xEE,0x77,0x33,0x11),(0,0,0x88,0xCC),(0x44,0x22,0x11,0x88))
_bzc=[]
for _c in range(9):
    for _p in range(2):
        _v=0
        for _k in range(4):
            for _t in range(3): _v|=snapbyte('B4',0x8A85+72*_t+36*_p+4*_c+_k)
        for _t in range(3):
            for _k in range(4): assert snapbyte('B4',0x8A85+72*_t+36*_p+4*_c+_k)==_v&_bzm[_t][_k]
        _bzc.append(_v)
_BZDT='DB '+','.join(str(_v) for _m in _bzm for _v in _m)+'\nDB '+','.join(str(_v) for _v in _bzc)+'\n'
_SCAN='''bzscan:
PUSH AF
LD A,(0xBB)
AND 0x10
JP Z,bzscx0
LD A,(0x85)
LD C,A
OR A
JP M,bzscx1
LD HL,LM_37E2
ADD HL,BC
LD A,(HL)
LD (0x11),A
LD A,(0x9D)
LD HL,0xA0
OR (HL)
LD L,0xA3
OR (HL)
AND 0xC0
JP NZ,bzscx2
POP AF
; (size) the blip position by czspar (this path is rare: SCAN called alone, not as MVEIT's pair); X1 Y1 are not
; left (dead: the sessions' dead-store census)
CALL czspar
LD A,C
LD (0x4D),A
LD B,0
czsdf:
@ACC set 4 -
LD A,(0x85)
LD C,A
LD HL,LB4_821D
ADD HL,BC
LD A,(0x0CC5)
AND 3
OR (HL)
LD D,A
AND 3
LD C,A
LD IX,bzdt
ADD IX,BC
LD A,D
AND 0xFC
RRCA
LD C,A
LD HL,bzdt+12
ADD HL,BC
LD C,(HL)
INC HL
LD D,(HL)
LD A,(0x4D)
LD L,A
LD A,(0x0CC8)
SUB L
LD (0x0CC6),A
LD A,(0x0CC8)
CP 195
JR NC,bzsc6
LD A,195
bzsc6:
LD E,A
RRCA
RRCA
AND 0x3E
OR 0x40
LD H,A
LD A,(0x0CC5)
AND 0xFC
ADD A,A
LD L,A
JR NC,bzsc7
INC H
bzsc7:
LD (0x0A),HL
LD A,E
AND 7
LD E,A
CALL bzcpc
BIT 0,E
JR Z,bzdd0
LD A,C
LD C,D
LD D,A
bzdd0:
LD B,2
bzddl:
LD A,C
AND (IX+0)
XOR (HL)
LD (HL),A
LD A,C
AND (IX+4)
JR Z,bzddz
INC L
XOR (HL)
LD (HL),A
DEC L
bzddz:
LD A,C
LD C,D
LD D,A
DEC B
JR Z,bzdd9
DEC E
JP P,bzddu
CALL bzrow
JR bzddl
bzddu:
LD A,H
SUB 8
LD H,A
JR bzddl
; up a character row (Y = E back to 7, SCH -= 2 in BBC layout, the CPC address up a row)
bzrow:
LD E,7
LD A,(0x0B)
SUB 2
LD (0x0B),A
LD A,L
SUB 64
LD L,A
LD A,H
SBC A,0
ADD A,0x38
LD H,A
RET
bzdd9:
LD A,(0x0CC6)
OR A
JR Z,bzscz
LD B,A
LD A,C
AND (IX+8)
LD C,A
LD A,D
AND (IX+8)
LD D,A
LD A,(IX+8)
CP 0x88
JR NZ,bzss1
LD HL,(0x0A)
LD A,L
ADD A,8
LD L,A
JR NC,bzss0
INC H
bzss0:
LD (0x0A),HL
bzss1:
LD HL,(0x0A)
LD A,E
PUSH BC
CALL bzcpc
POP BC
LD A,B
OR A
JP M,bzsdn
DEC B
JR Z,bzsu9
bzsup:
DEC E
JP P,bzsu1
CALL bzrow
JR bzsu2
bzsu1:
LD A,H
SUB 8
LD H,A
bzsu2:
LD A,C
LD C,D
LD D,A
XOR (HL)
LD (HL),A
DJNZ bzsup
bzsu9:
LD A,(0x4D)
DEC A
JR bzscex
bzscz:
LD A,(0x0CC8)
bzscex:
AND 7
LD E,A
SCF
JR bzsct
bzsdn:
INC E
LD A,E
CP 8
JR NZ,bzsd1
LD E,0
LD A,(0x0B)
ADD A,2
LD (0x0B),A
LD A,L
ADD A,64
LD L,A
LD A,H
ADC A,0
SUB 0x38
LD H,A
JR bzsd2
bzsd1:
LD A,H
ADD A,8
LD H,A
bzsd2:
LD A,C
LD C,D
LD D,A
XOR (HL)
LD (HL),A
INC B
JR NZ,bzsdn
LD A,(0x4D)
INC A
AND 7
LD E,A
; (size) both exits share the tail (the ACCCON clear and the loads keep the carry: set above, clear from the AND here)
bzsct:
LD C,0
@ACC clr 4 -
LD A,9
LD B,0
LD D,0
RET
bzscx0:
POP AF
LD A,0
RET
bzscx1:
POP AF
LD A,0x10
RET
bzscx2:
LD L,A
POP AF
LD A,L
RET
bzcpc:
ADD A,A
ADD A,A
ADD A,A
LD B,A
LD A,H
AND 7
OR L
RRCA
RRCA
RRCA
LD L,A
LD A,H
RRCA
RRCA
RRCA
AND 0x1F
ADD A,0x38+ZS3H
ADD A,B
LD H,A
LD B,0
RET
;-
bzdt:
'''+_BZDT+'''czspar:
LD HL,(0x9D)
LD A,L
BIT 7,H
JR Z,bzsc2p
NEG
bzsc2p:
ADD A,125
LD (0x0CC5),A
AND 0xFE
LD B,A
LD HL,(0xA3)
LD A,L
SRL A
SRL A
BIT 7,H
JR NZ,bzsc3bp
NEG
bzsc3bp:
ADD A,220
LD C,A
LD HL,(0xA0)
LD A,L
SRL A
BIT 7,H
JR NZ,bzsc4p
NEG
bzsc4p:
ADD A,C
SUB 194
CP 53
JR NC,bzsc5p
ADD A,194
bzsc5bp:
LD H,A
LD (0x0CC8),A
RET
bzsc5p:
CP 190
LD A,246
JR C,bzsc5bp
LD A,194
JR bzsc5bp

; (R6) czscan_e does not set COL: the blip is drawn by czsdf with the colour from its own table, and COL is dead
; (LL9's head sets it before any reader; the dead-store census over the gate and sessions records none).
; ---- deferred erase.  MVEIT's first SCAN (czscan_e) only records the blip it would XOR away (valid, dX1, Y1,
; Y2 at &CC9-&CCD, scratch: the native SCAN does not use dstab); its second SCAN (czscan_d) draws the new blip,
; and when that is the same blip both XORs cancel: only the leftovers (SC, Y2, registers) are produced, by the
; draw without screen writes or the bank switch-in.  Otherwise, and at MVD1, the old blip is drawn first.
czscan_d:
LD A,(0x0CC9)
OR A
JP Z,bzscan
czscan_d1:
LD A,(0xBB)
AND 0x10
JR Z,czsd1
LD A,(0x85)
LD C,A
OR A
JP M,czsd1
LD A,(0x9D)
LD HL,0xA0
OR (HL)
LD L,0xA3
OR (HL)
AND 0xC0
JR NZ,czsd1
XOR A
LD (0x0CC9),A
CALL czspar
LD A,C
LD (0x4D),A
LD A,(0x0CCA)
LD HL,0x0CC5
CP (HL)
JR NZ,czsd2
LD A,(0x0CCB)
LD L,0xC8
CP (HL)
JR NZ,czsd2
LD A,(0x0CCD)
LD HL,0x4D
CP (HL)
JR NZ,czsd2
LD B,0
LD D,B
LD A,9
RET
czsd2:
LD HL,(0x0CC5)
PUSH HL
LD A,(0x0CC8)
LD H,A
LD A,(0x4D)
LD L,A
PUSH HL
CALL czsold
POP HL
LD A,L
LD (0x4D),A
LD A,H
LD (0x0CC8),A
POP HL
LD (0x0CC5),HL
LD B,0
JP czsdf
czsd1:
PUSH AF
PUSH BC
PUSH DE
CALL czflush
POP DE
POP BC
POP AF
JP bzscan
czflush:
LD A,(0x0CC9)
OR A
RET Z
czsold:
XOR A
LD (0x0CC9),A
LD A,(0x0CCA)
LD (0x0CC5),A
LD A,(0x0CCB)
LD (0x0CC8),A
LD A,(0x0CCD)
LD (0x4D),A
LD B,0
JP czsdf
'''
if _NSCAN: O("B4",0x8101,0x821D,"@J  bzscan")
_SCC,_SCJ=("CALL czscan_e","JP czscan_d") if _NSCAN else ("@C LB4_8101","@J  LB4_8101")

O('B4',0xB59D,0xB83A,f'''LD A,(0xBB)
AND 0xA0
@J NZ bzMV30
LD HL,(0x84)
LD A,(0x7D)
XOR L
AND 15
JR Z,bzMV3c
bzMV3:
LD A,H
OR A
@J M bzmv40
LD A,(0xBC)
OR A
@J P bzMV30
LD A,H
LD C,A
CP 1
JR Z,bzMV26
LD A,(0x7D)
XOR L
AND 7
@J NZ bzMV30
bzMV26:
SCF
@C LM_767E
@J  bzMV30
bzMV3c:
@C LB4_A68F
LD HL,(0x84)
JR bzMV3
LB4_B749:
@J  bzmtx1''')
# MVEIT's body lives with the lighting code (52_b4light.py appends it there): the entry above stays a small
# unit the partitioner may bind to TACTICS (which drops its caller's frame) without dragging the body along.
# (speed) MV30's rotation runs in the shadow set from its first test to MV45 (one EXX each way, not one pair a
# product): mu16r leaves the product (P+2 P+1) in DE, not in P (P's stores between are dead: the next product or the
# end's store overwrites them, and only this code reads them), and the MVT6 steps are in line (_mt6r: same sign ADD,
# the other sign by bzrn) with the coordinate loaded by LD HL,(nn).  C = q, B = the product's sign; the end stores P
# as the 6502 leaves it (x, or the coordinate when ALP1 = 0).
def mu16r(ahi,alo):
    return f'''LD A,({ahi})
{m8('LD B,A')}
LD IYH,A
LD A,({alo})
{m8('')}
ADD A,B
LD E,A
LD A,IYH
ADC A,0
LD D,A
'''
def _mt6r(k,sa,sb,t):
    # (t+2 t+1 t) coordinate +/- DE with the sign sa EOR (sb) -> HL magnitude, A sign (the old bzmt6's results)
    return f'''LD A,{sa}
LD HL,{sb}
XOR (HL)
LD B,A
LD L,{t+2}
XOR (HL)
LD HL,({t})
JP M,bzrn{k}
ADD HL,DE
LD A,B
bzrd{k}:
'''
_RNT=''.join(f'bzrn{k}:\nCALL bzrn\nJP bzrd{k}\n' for k in (1,2,4))
# (speed) czscan_e (MVEIT's first SCAN, its only caller) in line at bzMV30's head: no CALL/RET (~7 NOPs a ship)
_SCE='''LD A,(0xBB)
AND 0x10
JR Z,czse0
LD A,(0x85)
LD C,A
OR A
JP M,czse0
LD A,(0x9D)
LD HL,0xA0
OR (HL)
LD L,0xA3
OR (HL)
AND 0xC0
JR NZ,czse0
; (size) the position by czspar (Y2 comes back in C: the record is &CCD, Y2 itself is left alone)
CALL czspar
LD A,C
LD (0x0CCD),A
LD A,(0x0CC5)
LD L,A
LD (0x0CCA),HL
LD A,1
LD (0x0CC9),A
LD B,0
LD D,0
JR czse1
czse0:
XOR A
LD (0x0CC9),A
LD B,A
czse1:
'''
_MVBODY=f'''bzMV30:
{_SCE}LD A,(183)
ADD A,A
ADD A,A
JP Z,bzq0
EXX
LD L,A
LD H,HIGH(LB4_9200)
LD C,(HL)
DEC H
LD B,(HL)
EXX
{_fml}bzq0:
LD A,(183)
LD HL,184
ADD A,(HL)
JP P,bzsp1
XOR A
bzsp1:
LD HL,(54)
LD DE,15
ADD HL,DE
CP (HL)
JR C,bzsp2
LD A,(HL)
bzsp2:
LD (183),A
XOR A
LD (184),A
EXX
LD A,(71)
OR A
JP Z,czrot0
LD C,A
{mu16r(157,156)}{_mt6r(1,'(73)',158,0x9F)}LD (150),A
LD (148),HL
czrot1:
LD A,(67)
OR A
JP Z,czrot2
LD C,A
{mu16r(149,148)}{_mt6r(2,'(150)',115,0xA2)}LD (164),A
LD (162),HL
{mu16r(163,162)}czrot3:
LD A,(150)
LD (161),A
LD HL,115
XOR (HL)
LD L,164
XOR (HL)
LD HL,(148)
JP P,bzMV43
ADD HL,DE
LD (159),HL
JR bzMV44
bzMV43:
SCF
SBC HL,DE
LD (159),HL
JR NC,bzMV44
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
LD (159),HL
LD A,(161)
XOR 0x80
LD (161),A
bzMV44:
LD A,(71)
OR A
JP Z,czrot4
LD C,A
{mu16r(160,159)}{_mt6r(4,'(72)',161,0x9C)}LD (158),A
LD (156),HL
LD (13),HL
JR czrotx
; ALP1 = 0 (czrot0, czrot4) or BET1 = 0 (czrot2): the product is 0 and MVT6 gives the coordinate back, with
; the sign byte's low bits from INWK+2 as the 6502's EORs leave them; the y step (MV43/MV44, its borrow) runs.
czrot0:
LD A,(0x9F)
LD (148),A
LD A,(0xA0)
LD (149),A
LD A,(0x9E)
AND 0x7F
LD C,A
LD A,(0xA1)
AND 0x80
OR C
LD (150),A
JP czrot1
czrot2:
LD A,(150)
AND 0x7F
LD C,A
LD A,(0xA4)
AND 0x80
OR C
LD (0xA4),A
LD DE,0
JP czrot3
czrot4:
LD HL,(0x9C)
LD (13),HL
czrotx:
EXX
LB4_B6BC:
; MV45: z -= DELTA (MVT1 with sign &80) inline; the rare carries into the middle byte go to bzmt1's tails
LD A,(117)
LD D,A
LD HL,0xA4
BIT 7,(HL)
LD L,0xA2
JR Z,g4s_45s
LD A,(HL)
ADD A,D
LD (HL),A
JR NC,g4s_45d
LD B,0x80
CALL g4s_mt1c
LD B,0
JR g4s_45d
g4s_45s:
LD A,(HL)
SUB D
LD (HL),A
JR NC,g4s_45d
LD B,0x80
CALL g4s_mtnc
LD B,0
g4s_45d:
LD D,0
LD A,(133)
AND 0x81
CP 0x81
JR NZ,bzMV45b
LD C,6
SCF
RET
bzMV45b:
CALL czv4
; (b4c11a0/deb6a50) a planet's half steps are in MVS5 itself, every iteration: inline with the planet shifts
LD A,(133)
OR A
JP P,bzhsp9
{_mvs5(186,((15,9),(17,11),(19,13)),True).replace('{done}','bzpl8')}bzpl8:
{_mvs5(185,((15,21),(17,23),(19,25)),True).replace('{done}','bzMV5p')}; (speed, parity round) the planet's MV5 (TYPE < 0 here): bit 4 set as MV5 does, then SCAN's TYPE < 0 exit in line
; (A = &10, X = TYPE, F from the OR A of the pending-erase flag, as czscan_d -> bzscan leaves them); a pending erase
; (never: czscan_e runs only for ships) goes on into czscan_d
bzMV5p:
LD A,(0xBB)
OR 0x10
LD (0xBB),A
AND 0xA0
JP NZ,bzMVD1
LD A,(0x0CC9)
OR A
JP NZ,czscan_d1
LD A,(133)
LD C,A
LD A,0x10
RET
{_cv5s(True)}{_cv5s(False)}bzhsp9:
{_mvs5(186,((15,9),(17,11),(19,13)),ool=True).replace('{done}','bzMV8')}bzMV8:
{_mvs5(185,((15,21),(17,23),(19,25))).replace('{done}','bzMV5')}bzMV5:
;
LD A,(0xBB)
OR 0x10
LD (0xBB),A
AND 0xA0
{_SCJ.replace('JP ','JP Z,').replace('@J  ','@J Z ')}
bzMVD1:
PUSH BC
PUSH DE
CALL czflush
POP DE
POP BC
LD A,(0xBB)
AND 0xEF
LD (0xBB),A
RET
; bzm5c: the out-of-line MVS5 (LM_3E62, X = H, Y = L) for one pair, BC DE IX IY kept (the QQ11 <> 0 pairs, the
; ships' pitch group); HL is kept as well (the ool loop steps X and Y in it)
bzm5c:
PUSH HL
PUSH BC
PUSH DE
PUSH IX
PUSH IY
LD C,H
LD E,L
@C LM_3E62
POP IY
POP IX
POP DE
POP BC
POP HL
RET
; MVT1 entry for SFS2 (A = 0 or &80, so S = 0): add R to the coordinate at INWK+X with sign A ((size) the 6502's
; S = 0 and T = sign are not stored: dead, the sessions' dead-store census)
bzmtx1:
ADD A,A
LD A,0
RRA
LD B,A
LD A,(122)
LD D,A
LD A,C
ADD A,0x9E
LD L,A
LD H,0
CALL bzmt1
LD B,0
LD D,0
RET
; bzmt1: 24-bit sign-magnitude (INWK+X .. +2) += sign B, magnitude D.  HL -> the sign byte (+2).  Keeps C, E.
bzmt1:
LD A,B
XOR (HL)
JP M,bzmtn
DEC L
DEC L
LD A,(HL)
ADD A,D
LD (HL),A
RET NC
g4s_mt1c:
INC L
INC (HL)
RET NZ
INC L
INC (HL)
LD A,(HL)
OR B
LD (HL),A
RET
bzmtn:
DEC L
DEC L
LD A,(HL)
SUB D
LD (HL),A
RET NC
g4s_mtnc:
INC L
LD A,(HL)
SUB 1
LD (HL),A
RET NC
INC L
LD A,(HL)
AND 0x7F
SUB 1
JR C,bzmtx
OR 0x80
XOR B
LD (HL),A
RET
bzmtx:
DEC L
DEC L
XOR A
SUB (HL)
LD (HL),A
INC L
LD A,0
SBC A,(HL)
LD (HL),A
INC L
LD A,1
SBC A,0
AND 0x7F
OR B
LD (HL),A
RET
; bzrn: MVT6's other-sign case for _mt6r: HL = |coordinate - DE|, A = its sign (B = the product's sign).  Uses A.
{_RNT}bzrn:
OR A
SBC HL,DE
LD A,B
JR C,bzrnm
XOR 0x80
RET
bzrnm:
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
LD A,B
RET
''' + _SCAN

# MV40 (planet and sun move, B416-B4DD) with local copies of 40_logic's native MULT3 and MVT3 (same segment).
O('B4',0xB83A,0xB901)
# ---- MV40 (planet and sun move) redesigned: 24-bit x 7-bit products accumulated in DE from the symmetric
# quarter-square table at HZ &DB00 (lo) / &DC00 (hi), H = its page throughout; m = |ALPHA| or |BETA| (<= 32) in B.
# K (product) is K3:K2:K1 = D:E:C with its sign in IXH, K0 in IXL.  Only INWK and K2+1..3 (148-150, read back)
# are stored; the 6502's P/Q/R/S/T/K leftovers are dead (overwritten before MLOOP).
_TLB='HIGH(mzTL)'   # the stardust's products (40_logic: fixed data, with mzqc)
def _czmac(first):
    # DE (+)= A*B, A <= 127, B <= 32; H = TL page in and out.  Uses L.
    if first:
        t='''ADD A,B
LD L,A
LD E,(HL)
INC H
LD D,(HL)
'''
    else:
        t='''ADD A,B
LD L,A
LD A,E
ADD A,(HL)
LD E,A
INC H
LD A,D
ADC A,(HL)
LD D,A
'''
    return t+'''LD A,L
SUB B
SUB B
LD L,A
DEC H
LD A,E
SUB (HL)
LD E,A
INC H
LD A,D
SBC A,(HL)
LD D,A
DEC H
'''
_czn=[0]
def _czl(s):
    _czn[0]+=1; return f'cz{s}{_czn[0]}'
def _cz8(src,first):
    # DE (+)= (src)*B for a byte 0..255: a >= 128 is (a-128)*m + 128*m
    b=_czl('b'); d=_czl('d')
    return f'''LD A,({src})
OR A
JP M,{b}
{_czmac(first)}JR {d}
{b}:
AND 0x7F
{_czmac(first)}LD A,B
RRCA
LD L,A
AND 0x80
ADD A,E
LD E,A
LD A,L
RES 7,A
ADC A,D
LD D,A
{d}:
'''
def _czmul24(src,k0=False):
    # (D:E:C:IXL) = |(src+2 src+1 src)| * B
    return _cz8(src,True)+('LD A,E\nLD IXL,A\n' if k0 else '')+'''LD E,D
LD D,0
'''+_cz8(src+1,False)+'''LD C,E
LD E,D
LD D,0
LD A,('''+str(src+2)+''')
AND 0x7F
'''+_czmac(False)
def _czmvt3(c):
    # (D:E:C) sign IXH  +=  coordinate at c (sign-magnitude, MVT3) -> D:E:C with sign in D
    n=_czl('n'); g=_czl('g'); z=_czl('z')
    return f'''LD A,({c+2})
XOR IXH
JP M,{n}
LD L,A
LD A,({c})
ADD A,C
LD C,A
LD A,({c+1})
ADC A,E
LD E,A
LD A,L
ADC A,D
AND 0x7F
OR IXH
LD D,A
JR {z}
{n}:
AND 0x7F
LD L,A
LD A,({c})
SUB C
LD C,A
LD A,({c+1})
SBC A,E
LD E,A
LD A,L
SBC A,D
JR C,{g}
OR IXH
XOR 0x80
LD D,A
JR {z}
{g}:
CALL czneg3
{z}:
'''
def _czstep(rat,src,flip,coord,k0=False,a_src2=False,direct=False):
    # B = |rat|; K = |src| * B with sign IXH = ((src+2) ^ rat ^ flip) & 0x80, then (if coord) MVT3 with coord.
    # rat = 0 gives K = 0, sign 0, so MVT3 returns the coordinate unchanged: load it instead.
    # a_src2: A holds (src+2) on entry (saves its reload).
    z=_czl('s'); d=_czl('e')
    if coord is not None:
        zc=f'LD A,({coord})\nLD C,A\nLD DE,({coord+1})\n'+('XOR A\nLD IXL,A\n' if k0 else '')
        tail=_czmvt3(coord)
        if direct:   # MVT3's inner exits jump straight to JP {d}'s target, not to the JP (the text is used whole)
            _zl=tail.rstrip('\n').split('\n')[-1][:-1]; tail=tail.replace(f'JP {_zl}\n',f'JP {d}\n')
    else:
        zc='LD IXH,A\nLD C,A\nLD D,A\nLD E,A\n'+('LD IXL,A\n' if k0 else '')
        tail=''
    fl='XOR 0x80\n' if flip else ''
    pre='LD C,A\n' if a_src2 else ''
    s2='LD A,C\n' if a_src2 else f'LD A,({src+2})\nLD C,A\n'
    # src 148 (bzmv40's second step) is entered just after C, E, D were stored to 148..150 and nothing
    # between touches C, D, E: take (150) from D, (149) from E and keep (148) in C.
    rg=src==148
    if rg: s2='LD A,D\n'
    ac='LD A,D' if rg else 'LD A,C'
    bcl='LD B,E' if rg else f'LD BC,({src})'
    # the product by dzm24: m-specialised Horner code, x = IYL:B:C, K3..K0 = D:E:H:L
    return f"""{pre}LD A,({rat})
LD H,A
ADD A,A
JR Z,{z}
LD L,A
{s2}XOR H
{fl}AND 0x80
LD IXH,A
{ac}
AND 0x7F
LD IYL,A
{bcl}
LD A,L
CALL dzm24
LD C,H
{'LD A,L' + chr(10) + 'LD IXL,A' + chr(10) if k0 else ''}{tail}JP {d}
{z}:
{zc}{d}:
"""
def _dzm24():
    # dzm24: A = 2m (m = 1..32: the callers' ADD A,A of |rat| doubles as their zero test) -> D:E:H:L = (IYL:B:C) * m,
    # x < 2^23.  Uses A.
    # (data role) the table first, dzm24 itself last (its own piece): link_tail places the unit that starts with the ALIGN
    # where the pad is least (it filled 24-52 bytes before), so the piece before must end at the unconditional JP
    # (speed) the table at page offset 2 (its unit page aligned by link_tail like 22_raster3's block, 2 bytes of pad), so
    # L = A = 2m indexes it: no ADD A,LOW(dzm24t-2)
    _dzh='''dzm24:
LD L,A
LD H,HIGH(dzm24t)
LD A,(HL)
INC L
LD H,(HL)
LD L,A
JP (HL)
'''
    t='''dzm24t_a:
ALIGN 256,0
DB 0,0
dzm24t:
ASSERT LOW(dzm24t)==2
ASSERT HIGH(dzm24t)==HIGH(dzm24t+63)
'''+''.join(f'DW dzmm{m}\n' if m<16 or m==32 else f'DW dzmmL+{31-m}\n' for m in range(1,33))
    # m >= 16 (0.19/iter of ~7): one shift-add loop for size (+~50 NOPs a call), A = the bits below m's leading one,
    # then a sentinel one (shifted out last), the code kept in A' while the product is shifted and added.
    # (size) m = 16..31 enter a ladder of NOPs at dzmmL + 31 - m, so A (dzm24's JP (HL) leaves the target's low
    # byte in A) = LOW(dzmmL) + 31 - m: the code 16 (m - 16) + 8 = 248 + 16 LOW(dzmmL) - 16 A (mod 256); m - 16
    # LD H,H (cpce stops on 4 NOPs in a row as a runaway) and +3 a call over a stub each (~1 NOP/iter, -41 bytes)
    t+='dzmm32:\nLD A,4\nJR dzmmG\ndzmmL:\n'+'LD H,H\n'*15+'''dzmm16:
ADD A,A
ADD A,A
ADD A,A
ADD A,A
NEG
ADD A,(248+16*(dzmmL&255))&255
'''
    t+="""dzmmG:
LD H,B
LD L,C
LD E,IYL
LD D,0
dzmmGl:
ADD A,A
RET Z
EX AF,AF'
ADD HL,HL
RL E
RL D
EX AF,AF'
JR NC,dzmmGl
EX AF,AF'
ADD HL,BC
LD A,E
ADC A,IYL
LD E,A
JR NC,$+3
INC D
EX AF,AF'
JR dzmmGl
"""
    # (size) the rarer m 6, 7, 14, 15 (0.13-0.24 calls/iter each) as 2*(x*j) (+ x) on j = m>>1: CALL dzmm<j> then
    # dzsh / dzsha (+11 NOPs a call, +22 for 14 and 15 whose j = 7 is itself composed)
    # (size) and 10, 11 (0.4-0.5 calls/iter) as 2*(x*5) (+ x), 9 as 2*(x*4) + x: +11 NOPs a call, -80 bytes (~5.3 B/NOP)
    t+="""dzmm6:
CALL dzmm3
JR dzsh
dzmm10:
CALL dzmm5
JR dzsh
dzmm11:
CALL dzmm5
JR dzsha
dzmm9:
CALL dzmm4
JR dzsha
dzmm7:
CALL dzmm3
JR dzsha
dzmm14:
CALL dzmm7
JR dzsh
dzmm15:
CALL dzmm7
dzsha:
ADD HL,HL
RL E
RL D
ADD HL,BC
LD A,E
ADC A,IYL
LD E,A
RET NC
INC D
RET
dzsh:
ADD HL,HL
RL E
RL D
RET
"""
    for m in (1,2,3,4,5,8,12,13):
        t+=f'dzmm{m}:\nLD H,B\nLD L,C\nLD A,IYL\nLD E,A\nLD D,0\n'
        bits=bin(m)[3:]; first=True
        # (R7, size) dzmm13's last shift-add is dzsha's (JP), dzmm12's last two shifts are dzmm8's (dzmm8s): +3 NOPs
        # a call (0.42 and 0.55 calls/iter)
        if m==13: bits=bits[:-1]
        if m==12: bits=bits[:-2]
        for k,b in enumerate(bits):
            if m==8 and k==1: t+='dzmm8s:\n'
            t+='ADD HL,HL\nRL E\n'+('' if first else 'RL D\n')
            if b=='1':
                t+='ADD HL,BC\nLD A,E\nADC A,IYL\nLD E,A\nJR NC,$+3\nINC D\n'
                first=False
            # a shift alone keeps acc < 2^24 only while no add has happened yet and acc < 2^23 before it
            elif first:
                first=False
        t+={13:'JP dzsha\n',12:'JR dzmm8s\n'}.get(m,'RET\n')
    return t+_dzh
# Steps 2 and 3 both use rat (0x42): if step 2 takes its zero path (A=0) so does step 3, and step 2's zero path
# only reloads 0xA2..A4 into C,E,D and stores them back unchanged, so jump straight to step 3's zero path.  On the
# nonzero path step 3's rat test always fails and its src bytes are already in C,E,D.  _czl call order is kept.
_c1=_czstep(0x86,0x9C,True,0x9F,direct=True)
_c2=_czstep(0x42,148,False,0xA2)
_c3z=_czl('s'); _c3e=_czl('e')
_i=_c2.index('JR Z,'); _j=_c2.index('\n',_i)
_c2=_c2[:_i]+'JP Z,'+_c3z+_c2[_j:_c2.rindex('JP ')]   # (_czstep's JR Z: this one goes further, to step 3's zero path)
_MV40=f'''
bzmv40:
{_c1}LD A,C
LD (148),A
LD (149),DE
{_c2}LD L,C
LD H,E
LD (0xA2),HL
LD A,D
LD (0xA4),A
LD A,(0x42)
LD H,A
ADD A,A
LD L,A
LD A,D
XOR H
CPL
AND 0x80
LD IXH,A
LD A,D
AND 0x7F
LD IYL,A
LD B,E
LD A,L
CALL dzm24
LD C,H
LD A,L
LD IXL,A
{_c3e}:
LD A,(150)
XOR IXH
JP M,czmv1
LD A,(148)
ADD A,C
LD (0x9F),A
LD A,(149)
ADC A,E
LD (0xA0),A
LD A,(150)
ADC A,D
JR czmv2
{_c3z}:
LD IXH,A
LD C,A
LD D,A
LD E,A
LD IXL,A
JP {_c3e}
czmv1:
LD A,(150)
AND 0x7F
LD IYL,A
LD A,(148)
LD L,A
LD A,C
SUB L
LD C,A
LD A,(149)
LD L,A
LD A,E
SBC A,L
LD E,A
LD A,D
SBC A,IYL
JR NC,czmv3
LD D,A
XOR A
SUB C
LD C,A
LD A,0
SBC A,E
LD E,A
LD A,0
SBC A,D
OR 0x80
czmv3:
LD L,A
LD A,C
LD (0x9F),A
LD A,E
LD (0xA0),A
LD A,L
XOR IXH
czmv2:
LD (0xA1),A
{(_czs:=_czstep(0x86,0x9F,False,0x9C,True))[:_czs.rindex("JP ")]}LD L,E
LD H,D
LD (0x9D),HL
LD A,C
LD (0x9C),A
LD B,0
LD D,0
JP LB4_B6BC
{_czs[_czs.rindex("JP "):].split(chr(10))[1]}
LD A,(0x9C)
LD C,A
LD A,(0x9D)
LD E,A
XOR A
LD IXL,A
LD B,A
LD D,A
JP LB4_B6BC'''

_MVBODY+=_MV40+chr(10)+_dzm24()


# czv4: MVS4 for the three orientation vectors (INWK+9, +15, +21), all alpha MADs then all beta MADs (the vectors
# are independent).  MAD: DE (sign-magnitude target) += |a|*m with sign (a ^ ms), M's ADD rules (a tie takes the
# product's sign); products from the symmetric QS table (H = its page; m = |ALPHA| <= 32 or |BETA| <= 8 in B,
# ms in C).  m = 0: each MAD just turns -0 into +0.  P/T1/T/R/S/Q leftovers are dead.
def _czmad():
    d=_czl('d'); e=_czl('e'); g=_czl('g'); n=_czl('n'); t=_czl('t'); u=_czl('u'); v=_czl('v')
    msub='ADD A,B\nLD L,A\nLD A,E\nSUB (HL)\nLD E,A\nINC H\nLD A,D\nSBC A,(HL)\nLD D,A\nLD A,L\nSUB B\nSUB B\nLD L,A\nDEC H\nLD A,E\nADD A,(HL)\nLD E,A\nINC H\nLD A,D\nADC A,(HL)\nLD D,A\nDEC H\n'
    return f"""LD L,A
XOR D
XOR C
JP M,{d}
LD A,L
AND 0x7F
{_czmac(False)}JP {e}
{d}:
LD A,L
AND 0x7F
BIT 7,D
JR NZ,{g}
{msub}OR A
JP M,{n}
JR NZ,{e}
OR E
JR NZ,{e}
LD D,0x80
JP {e}
{n}:
XOR A
SUB E
LD E,A
SBC A,A
SUB D
OR 0x80
LD D,A
JP {e}
{g}:
{msub}OR A
JP P,{t}
CP 0x80
JR NZ,{e}
LD A,E
OR A
JR NZ,{e}
LD D,A
JP {e}
{t}:
XOR A
SUB E
LD E,A
SBC A,A
SUB D
AND 0x7F
LD D,A
{e}:
"""
# (speed) a negative target's path keeps the sign bit through msub (DE = &8000 + |t| - p: bit 7 set iff |t| >= p,
# &8000 is -0 -> +0; else the magnitude is -DE AND &7FFF), no RES 7,D / SET 7,D
# (size) the MAD's opposite-sign path (a magnitude subtract, -0 and sign fix-ups: ~89 bytes) as one subroutine
# czmadd shared by the 12 MADs, the same-sign path (czmac) still inline: ~14 calls/iter, +8 NOPs a call, ~940 bytes less
_czmad_full=_czmad
def _czmadd():
    t=_czmad_full()
    e=t[t.rindex('\n',0,len(t)-1)+1:-2]
    d=t[t.index('JP M,')+5:t.index('\n',t.index('JP M,'))]
    body=t[t.index(f'\n{d}:\n')+len(f'\n{d}:\n'):-len(f'{e}:\n')]
    body=body.replace(f'JP {e}\n','RET\n').replace(f'JR NZ,{e}\n','RET NZ\n').replace(f'JR Z,{e}\n','RET Z\n')
    assert e not in body
    return 'czmadd:\n'+body+'RET\n'
# (size) the whole MAD as one subroutine czmad (sign test, the same-sign path czmac, a tail jump to czmadd for the
# other): 12 sites of ~50 bytes become CALLs; +5 NOPs a same-sign MAD (CALL/RET for the JP round czmadd's call),
# ~13.7/iter; the opposite-sign path costs the same as before.  czmadn (the first MAD of each pair) negates A first
def _czmad():
    return 'CALL czmad\n'
# (speed, parity round) czmadn has its own same-sign body: the negated a is the sign test's other branch (JP P), no
# XOR &80 (2 NOPs a pair, 13.9/iter); czmadd reads only a's low 7 bits
_CZMAD='czmadn:\nLD L,A\nXOR D\nXOR C\nJP P,czmadd\nLD A,L\nAND 0x7F\n'+_czmac(False)+'RET\nczmad:\nLD L,A\nXOR D\nXOR C\nJP M,czmadd\nLD A,L\nAND 0x7F\n'+_czmac(False)+'RET\n'
def _czv4():
    t="""czv4:
LD H,"""+_TLB+"""
LD A,(0x86)
LD C,A
AND 0x7F
JR Z,czv4az
LD B,A
XOR C
LD C,A
"""
    for b in (0xA5,0xAB,0xB1):
        t+=f'LD DE,({b+2})\nLD A,({b+1})\nCALL czmadn\n'+f'LD ({b+2}),DE\nLD A,D\nLD DE,({b})\n'+_czmad()+f'LD ({b}),DE\n'
    # (size) m = 0: the six -0 -> +0 fix-ups by czm0f (alpha: INWK+9/11, +15/17, +21/23; H re-made for the beta MADs)
    t+='JR czv4b\nczv4az:\nLD HL,0xA6\nCALL czm0f\nLD H,'+_TLB+'\n'
    t+="""czv4b:
LD A,(0x42)
LD C,A
AND 0x7F
JR Z,czv4bz
LD B,A
XOR C
LD C,A
"""
    for b in (0xA5,0xAB,0xB1):
        t+=f'LD DE,({b+2})\nLD A,({b+5})\nCALL czmadn\n'+f'LD ({b+2}),DE\nLD A,D\nLD DE,({b+4})\n'+_czmad()+f'LD ({b+4}),DE\n'
    # (beta: INWK+11/13, +17/19, +23/25)
    t+='LD B,0\nLD D,0\nRET\nczv4bz:\nLD HL,0xA8\nCALL czm0f\n'
    # (size) no leftovers: the 6502's last MAD leaves Q, R, S, T, T1, P, which LL9 overwrites in flight; in the charts
    # and other views (QQ11 <> 0) they are dead too (no read before the next write: every cov session's live masks
    # have them dead at every snapshot with QQ11 <> 0, and nothing between MVEIT and MLOOP reads them)
    t+='''LD D,0
RET
; czm0f: the -0 -> +0 fix-ups of three vectors' two words (HL -> the first high byte; words at +0 and +2, vectors 6
; apart): a target -0 that a zero MAD (m = 0) leaves as +0.  Exit B = 0, HL and A changed, C D E kept.
czm0f:
LD B,3
czm0fa:
LD A,(HL)
CP 0x80
JR NZ,czm0fb
DEC L
LD A,(HL)
INC L
OR A
JR NZ,czm0fb
LD (HL),A
czm0fb:
INC L
INC L
LD A,(HL)
CP 0x80
JR NZ,czm0fc
DEC L
LD A,(HL)
INC L
OR A
JR NZ,czm0fc
LD (HL),A
czm0fc:
INC L
INC L
INC L
INC L
DJNZ czm0fa
RET
'''
    return t
# (speed) czv4 in line at its only call (bzMV45b): no CALL/RET (8 NOPs, 2.55 calls/iter); the BETA = 0 exit (0.28/iter)
# out of line, back by JP
_cz4=_czv4()
_k=_cz4.index('LD B,0\nLD D,0\nRET\nczv4bz:')
_ool=_cz4[_k+len('LD B,0\nLD D,0\nRET\n'):].replace('LD D,0\nRET\n; czm0f','LD D,0\nJP czv4x\n; czm0f',1)
assert 'JP czv4x' in _ool and _MVBODY.count('CALL czv4\n')==1
_MVBODY=_MVBODY.replace('CALL czv4\n',_cz4[:_k].replace('JR Z,czv4bz','JP Z,czv4bz')+'LD B,0\nLD D,0\nczv4x:\n')
_MVBODY+='\n'+_ool+_cv5neg()+_CZMAD+_czmadd()
# MVT3's rare borrow (0.15/iter over its three copies): D:E:C = -(A:E:C) as a magnitude, with the sign IXH
_MVBODY+='''
czneg3:
LD D,A
XOR A
SUB C
LD C,A
LD A,0
SBC A,E
LD E,A
LD A,0
SBC A,D
AND 0x7F
OR IXH
LD D,A
RET
'''


# ---------------- leaf maths of the ship pipeline ----------------
# TIS2: A = 96*|A|/Q (6-bit restoring division, then *1.5), sign from Y = A.  Keeps X.
# (no caller in the port: dropped)
O('B4',0xA715,0xA766)

# LL5: Q = SQRT(R Q), bit-pair method on HL = (remainder : incoming bits), root in D.  Exit A = X = remainder,
# Y = 0 as the 6502; (size) the 6502's T = S = 0 is not made (dead: the gate's and the sessions' dead-store census).
_sq='OR A\nSBC HL,DE\nJR NC,$+3\nADD HL,DE\nCCF\nRL D\nADD HL,HL\nADD HL,HL\n'
O('B4',0xA7E1,0xA81B,'''LD HL,(121)
LD C,L
LD L,H
LD H,0
LD DE,0x0040
CALL bzsq4
LD L,C
CALL bzsq4
LD A,D
LD (121),A
XOR A
LD D,A
LD E,A
LD A,H
LD C,A
RET
; four root steps (counted: LL5 runs well under 0.01 times an iteration); B = 0 after
bzsq4:
LD B,4
bzsq4l:
'''+_sq+'''DJNZ bzsq4l
RET''')

# NORM: XX15 = 96 * XX15 / |XX15|.  Squares from QS[2a]; the sum (R Q); LL5 and TIS2 x3 inline (local copy bznti).
# Only XX15 is made: the 6502's P, Q, R, S, T leftovers are dead (TIDY, the only caller, rewrites them first).
_TIS='''LD E,A
AND 0x7F
CP D
JR NC,bznti4
LD H,D
''' + 'ADD A,A\nCP H\nJR C,$+3\nSUB H\nRL B\n'*5 + '''ADD A,A
CP H
LD A,B
RLA
CPL
AND 0x3F
LD (124),A
LD B,A
SRL A
ADC A,B
BIT 7,E
LD B,0
RET Z
OR 0x80
RET
bznti4:
LD A,E
AND 0x80
OR 0x60
RET'''
# NORM square root: E keeps the low byte of R Q; depths 0 and 1 of the normalisation are unrolled (dzqk<k> = k double
# shifts), each with its own copy of the dzSQT guess + correction; depths 2-6 (no gate iteration reaches them) share
# one copy in a loop with the count in C (dzqkl/dzqkf), for size; after six, H = 0 gives D = 0.
def _dzlk(s):
    return f'''LD B,H
LD C,L
ADD A,LOW(LB7_AE32-64)
LD L,A
ADC A,HIGH(LB7_AE32-64)
SUB L
LD H,A
LD D,(HL)
LD A,D
INC A
JR Z,dzqx{s}
LD L,A
LD H,HIGH(LM_7000)/2
ADD HL,HL
LD A,C
SUB (HL)
INC H
INC H
LD A,B
SBC A,(HL)
JR C,dzqx{s}
INC D
dzqx{s}:
'''
O('B4',0xA3F1,0xA43B,'''LD HL,(0x4A)
LD A,L
ADD A,A
LD E,A
LD A,H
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
LD A,(0x4C)
ADD A,A
LD L,A
LD E,A
LD A,(DE)
ADD A,C
LD E,A
LD A,(HL)
ADC A,B
LD L,E
LD H,A
CP 64
JP C,dzqk1
'''+_dzlk(0)+'''dzqr:
LD A,D
LD L,A
LD H,HIGH(LM_7000)/2
ADD HL,HL
LD A,E
SUB (HL)
LD C,A
XOR A
LD B,A
LD A,(0x4A)
'''+_TIS.replace('JR NC,bznti4\n','JR C,bzntd0\nLD A,E\nAND 0x80\nOR 0x60\nJR bzntz0\nbzntd0:\n').replace('BIT 7,E\nLD B,0\nRET Z\nOR 0x80\nRET\nbznti4:\nLD A,E\nAND 0x80\nOR 0x60\nRET','XOR E\nAND 0x7F\nXOR E').replace('LD (124),A\n','')+'''
bzntz0:
LD (0x4A),A
LD A,(0x4B)
'''+_TIS.replace('JR NC,bznti4\n','JR C,bzntd1\nLD A,E\nAND 0x80\nOR 0x60\nJR bzntz1\nbzntd1:\n').replace('BIT 7,E\nLD B,0\nRET Z\nOR 0x80\nRET\nbznti4:\nLD A,E\nAND 0x80\nOR 0x60\nRET','XOR E\nAND 0x7F\nXOR E').replace('LD (124),A\n','')+'''
bzntz1:
LD (0x4B),A
LD A,(0x4C)
'''+_TIS.replace('bznti4','bznti42').replace('LD (124),A\n','').replace('RET Z','JR Z,bzntz2').replace('OR 0x80\nRET','OR 0x80\nJR bzntz2').replace('OR 0x60\nRET','OR 0x60\nLD B,0')+'''
bzntz2:
LD (0x4C),A
LD D,0
RET
'''+''.join(f'dzqk{k}:\nADD HL,HL\nADD HL,HL\nLD A,H\nCP 64\nJR C,dzqk{k+1}\n'+_dzlk(k)+'SRL D\n'*k+'JP dzqr\n' for k in range(1,2))+'''dzqk2:
LD C,1
dzqkl:
INC C
ADD HL,HL
ADD HL,HL
LD A,H
CP 64
JR NC,dzqkf
LD A,C
CP 6
JR C,dzqkl
LD A,H
LD D,0
OR A
JP Z,dzqr
INC D
JP dzqr
dzqkf:
PUSH BC
'''+_dzlk('L')+'''POP BC
dzqks:
SRL D
DEC C
JR NZ,dzqks
JP dzqr
''')
# (data role) dzSQT, floor(sqrt(256 h)) for h = 64..255, is the meridian's pis_t (B7 &AE32, the same 192 bytes, asserted):
# NORM reads that (16-bit address arithmetic: no alignment), one copy in fixed RAM instead of two
assert all(snapbyte('B7',0xAE32+_i)==__import__('math').isqrt((_i+64)*256) for _i in range(192)),'pis_t'
refs['B7'].add(0xAE32)

# LL28: R = 256*A/Q by logs (R = 255 if A >= Q).  X dead at every caller; Y kept.
O('B4',0xA81B,0xA845,'''LD HL,121
CP (HL)
JR NC,bzll2
OR A
JR Z,bzllfx
LD D,A
LD C,(HL)
LD L,A
LD H,HIGH(LB4_9200)
LD A,(HL)
LD L,C
SUB (HL)
DEC H
LD L,D
LD A,(HL)
LD L,C
SBC A,(HL)
JR NC,bzll2
LD C,A
LD L,A
INC H
INC H
LD A,(HL)
LD (122),A
RET
bzllfx:
LD C,A
LD (122),A
RET
bzll2:
LD A,255
LD (122),A
RET''')

# (LL38, B4:A845, has no caller in the port: 99_dead.py)

# LL51: XX12 = XX16 (3 rows) . XX15, by logs.  x,y logs in BC, DE; z logs in BC'.  R in IXL, S in IXH.
def _fm(rh,rl):
    z=_u('z'); d=_u('d')
    return f'''OR A
JR Z,{d}
LD L,A
LD H,HIGH(LB4_9200)
LD A,(HL)
ADD A,{rl}
DEC H
LD A,(HL)
ADC A,{rh}
JR NC,{z}
LD L,A
INC H
INC H
LD A,(HL)
JR {d}
{z}:
XOR A
{d}:
'''
def _lg(src,rh,rl):
    s=_u('g')
    return f'''LD A,({src})
LD L,A
LD H,HIGH(LB4_9200)
LD {rl},(HL)
DEC H
LD {rh},(HL)
OR A
JR NZ,{s}
LD {rh},A
LD {rl},A
{s}:
'''
_t=_lg(0x4A,'B','C')+_lg(0x4C,'D','E')+'EXX\n'+_lg(0x4E,'B','C')+'LD DE,0x24\nEXX\nLD HL,0x50\n'
# (size) the three rows in one loop: DE' walks the XX16 row (0x24 + 6i ..), the pushed HL the XX12 pair (0x50 + 2i)
# (0.12 calls/iter, ~25 NOPs a row more, ~280 bytes less)
_rd='EXX\nLD A,(DE)\nINC DE\nEXX\n'
n1=_u('n'); r1=_u('r'); s1=_u('s'); n2=_u('n'); o2=_u('o')
_t+=f'''bzll51:
PUSH HL
{_rd}{_fm('B','C')}LD IXL,A
{_rd}LD HL,0x4B
XOR (HL)
LD IXH,A
{_rd}{_fm('D','E')}LD IYL,A
{_rd}LD HL,0x4D
XOR (HL)
XOR IXH
JP M,{n1}
LD A,IYL
ADD A,IXL
LD IXL,A
JR {s1}
{n1}:
LD A,IXL
SUB IYL
JR NC,{r1}
NEG
LD IXL,A
LD A,IXH
XOR 0x80
LD IXH,A
JR {s1}
{r1}:
LD IXL,A
{s1}:
EXX
LD A,(DE)
INC DE
{_fm('B','C')}EXX
LD IYL,A
{_rd}LD HL,0x4F
XOR (HL)
XOR IXH
JP M,{n2}
LD A,IYL
ADD A,IXL
JR {o2}
{n2}:
LD A,IXL
SUB IYL
JR NC,{o2}
NEG
LD L,A
LD A,IXH
XOR 0x80
LD IXH,A
LD A,L
{o2}:
POP HL
LD (HL),A
INC L
LD A,IXH
LD (HL),A
INC L
LD A,L
CP 0x56
JP NZ,bzll51
'''
# (size) LL51's exit leaves Q (read) but not R and S (dead: the gate's and the sessions' dead-store census)
O('B4',0xA865,0xA8E6,_t+'''LD A,(0x4E)
LD (121),A
RET''')
O('B4',0xA8F8,0xA992)                 # (no caller)
# (92fdf71) upstream's part 6 takes XX16 untransposed with logs patched by LL42M; the native LL48 (below) takes
# LL51's (transposed) matrix and patches its own logs: LL42P's and LL48G's LL42M call become the old transpose
# (XX16 2-3 <-> 6-7, 4-5 <-> 12-13, 10-11 <-> 14-15), and LL42M is dead
_XX16T="LD HL,(38)\nLD DE,(42)\nLD (38),DE\nLD (42),HL\nLD HL,(40)\nLD DE,(48)\nLD (40),DE\nLD (48),HL\nLD HL,(46)\nLD DE,(50)\nLD (46),DE\nLD (50),HL\nLD D,0\n"
# LL48G (H_LL42's gun vertex, F_GUN's Y = its offset in the vertex data): _XX16T loads DE, so Y (E) is kept in IXL
# across it (it was lost: the loop then looked at another vertex, and a ship firing at us drew no beam unless E
# came out of the transpose as the gun's offset by chance)
# one copy of the XX16 transpose (bzxt16), called from both sites: 43 bytes for 0.9 NOPs/iter
O('B4',0xA992,0xA99A,'LD IXL,E\nCALL bzxt16\nLD E,IXL\nJP LB4_AEB0\nbzxt16:\n'+_XX16T+'RET')
O('B4',0xA99A,0xAA61)                 # LL42M (no caller)
O('B4',0xAE96,0xAE99,'CALL bzxt16')

# ---------------- LL48..LL50: vertex loop (explosions and the gun), LL61, LL62, LL70 ----------------
# Per vertex: visibility, LL51 rotate, add the ship position (16-bit HL), z clamp, LL57S shift in registers,
# two divisions, XX3 screen coordinates.  Zero-page temporaries that are dead after the loop (the shifted XX15
# but for XX15+4, T, Q, R, S, widget) are not left as the 6502 leaves them.
def _nib(hi):
    return ('LD A,(HL)\nRRCA\nRRCA\nRRCA\nRRCA\nAND 0x0F\n' if hi else 'LD A,(HL)\nAND 0x0F\n')+'LD C,A\nADD A,0x14\nLD E,A\nLD A,(DE)\nOR A\nJR NZ,bzv48v\n'
def _xy(sgn_src,pos,v,vs,dst,sgn_dst):
    a=_u('a'); n=_u('n')
    return f'''LD A,({sgn_src})
LD ({sgn_dst}),A
LD B,A
LD HL,({pos})
LD A,({v})
LD E,A
LD A,({vs})
XOR B
JP M,{n}
ADD HL,DE
JR {a}
{n}:
SBC HL,DE
JR NC,{a}
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
LD A,B
XOR 0x80
LD ({sgn_dst}),A
{a}:
{'' if dst is None else 'LD ('+str(dst)+'),HL'+chr(10)}'''
O('B4',0xAEB0,0xB298,f'''; per ship (LL48 entry): the logs and sign bytes of the 9 XX16 entries are patched into czv51 (0 -> log 0, so its
; products come out 0 as the 6502's BEQ makes them).
LD H,HIGH(LB4_9200)
LD A,(36)
CALL bzlogk
czk0z:
LD (czk0a+1),A
LD A,L
LD (czk0b+1),A
LD A,(37)
LD (czk0s+1),A
LD A,(38)
CALL bzlogk
czk1z:
LD (czk1a+1),A
LD A,L
LD (czk1b+1),A
LD A,(39)
LD (czk1s+1),A
LD A,(40)
CALL bzlogk
czk2z:
LD (czk2a+1),A
LD A,L
LD (czk2b+1),A
LD A,(41)
LD (czk2s+1),A
LD A,(42)
CALL bzlogk
czk3z:
LD (czk3a+1),A
LD A,L
LD (czk3b+1),A
LD A,(43)
LD (czk3s+1),A
LD A,(44)
CALL bzlogk
czk4z:
LD (czk4a+1),A
LD A,L
LD (czk4b+1),A
LD A,(45)
LD (czk4s+1),A
LD A,(46)
CALL bzlogk
czk5z:
LD (czk5a+1),A
LD A,L
LD (czk5b+1),A
LD A,(47)
LD (czk5s+1),A
LD A,(48)
CALL bzlogk
czk6z:
LD (czk6a+1),A
LD A,L
LD (czk6b+1),A
LD A,(49)
LD (czk6s+1),A
LD A,(50)
CALL bzlogk
czk7z:
LD (czk7a+1),A
LD A,L
LD (czk7b+1),A
LD A,(51)
LD (czk7s+1),A
LD A,(52)
CALL bzlogk
czk8z:
LD (czk8a+1),A
LD A,L
LD (czk8b+1),A
LD A,(53)
LD (czk8s+1),A
; loop invariants patched in (V, XX4, XX20); XX17 lives in IYH and CNT in IYL, stored at the exit
LD HL,(0x3A)
LD (dzv48a+1),HL
INC HL
INC HL
INC HL
LD (dzv48b+1),HL
LD A,(0x8D)
LD (dzv48c+1),A
LD A,(0x8E)
LD (dzv50a+1),A
LD A,(0x8A)
LD IYL,A
bzv48:
LD IYH,E
dzv48b:
LD HL,0
ADD HL,DE
LD A,(HL)
LD (0x7C),A
AND 0x1F
dzv48c:
CP 0
JP C,bzv50
INC HL
LD A,(HL)
AND 0x0F
ADD A,0x14
LD C,A
LD A,(BC)
OR A
JR NZ,bzv48w
LD A,(HL)
RRCA
RRCA
RRCA
RRCA
AND 0x0F
ADD A,0x14
LD C,A
LD A,(BC)
OR A
JR NZ,bzv48w
INC HL
LD A,(HL)
AND 0x0F
ADD A,0x14
LD C,A
LD A,(BC)
OR A
JR NZ,bzv48w
{_nib(1)}JP bzv50
bzv48v:
LD E,IYH
bzv48w:
dzv48a:
LD HL,0
ADD HL,DE
EX DE,HL
czv51:
; DE -> the vertex (x, y, z); XX15 is not stored (the caller overwrites all of it); Q = z as the 6502 leaves it.
LD H,HIGH(LB4_9200)
LD A,(DE)
INC DE
INC DE
LD L,A
OR A
JR Z,czl4a
LD C,(HL)
DEC H
LD B,(HL)
INC H
JR czm4a
czl4a:
LD C,A
LD B,A
czm4a:
LD A,(DE)
DEC DE
LD L,A
OR A
JR Z,czl4z
LD A,(HL)
LD IXL,A
DEC H
LD A,(HL)
LD IXH,A
czl4e:
LD A,(DE)
LD L,A
OR A
JR Z,czl4c
LD D,(HL)
INC H
LD E,(HL)
INC H
czm4c:
EXX
LD A,(0x7C)
LD D,A
ADD A,A
LD E,A
ADD A,A
LD H,A
EXX
LD A,C
czk0a:
ADD A,0
LD A,B
czk0b:
ADC A,0
JR NC,czk0z0
LD L,A
LD A,(HL)
czk0d:
EXX
LD B,A
LD A,D
czk0s:
XOR 0
LD C,A
EXX
LD A,E
czk1a:
ADD A,0
LD A,D
czk1b:
ADC A,0
JR NC,czk1z0
LD L,A
LD A,(HL)
czk1d:
EXX
LD L,A
LD A,E
czk1s:
XOR 0
XOR C
JP M,czr0n
LD A,B
ADD A,L
LD B,A
czr0d:
EXX
LD A,IXL
czk2a:
ADD A,0
LD A,IXH
czk2b:
ADC A,0
JR NC,czk2z0
LD L,A
LD A,(HL)
czk2d:
EXX
LD L,A
LD A,H
czk2s:
XOR 0
XOR C
JP M,czq0n
LD A,B
ADD A,L
JR czq0d
czk0z0:
XOR A
JR czk0d
czk1z0:
XOR A
JR czk1d
czk2z0:
XOR A
JR czk2d
czl4z:
LD IXL,A
LD IXH,A
DEC H
JR czl4e
czl4c:
LD E,A
LD D,A
INC H
INC H
JR czm4c
czr0n:
LD A,B
SUB L
LD B,A
JR NC,czr0d
NEG
LD B,A
LD A,C
XOR 0x80
LD C,A
JR czr0d
czq0n:
LD A,B
SUB L
JR NC,czq0d
NEG
LD L,A
LD A,C
XOR 0x80
LD C,A
LD A,L
czq0d:
LD (80),A
LD A,C
LD (81),A
EXX
LD A,C
czk3a:
ADD A,0
LD A,B
czk3b:
ADC A,0
JR NC,czk3z0
LD L,A
LD A,(HL)
JR czk3d
czk3z0:
XOR A
czk3d:
EXX
LD B,A
LD A,D
czk3s:
XOR 0
LD C,A
EXX
LD A,E
czk4a:
ADD A,0
LD A,D
czk4b:
ADC A,0
JR NC,czk4z0
LD L,A
LD A,(HL)
czk4d:
EXX
LD L,A
LD A,E
czk4s:
XOR 0
XOR C
JP P,czr1p
LD A,B
SUB L
JR NC,czr1w
NEG
LD B,A
LD A,C
XOR 0x80
LD C,A
JR czr1d
czk4z0:
XOR A
JR czk4d
czr1p:
LD A,B
ADD A,L
czr1w:
LD B,A
czr1d:
EXX
LD A,IXL
czk5a:
ADD A,0
LD A,IXH
czk5b:
ADC A,0
JR NC,czk5z0
LD L,A
LD A,(HL)
JR czk5d
czk5z0:
XOR A
czk5d:
EXX
LD L,A
LD A,H
czk5s:
XOR 0
XOR C
JP M,czq1n
LD A,B
ADD A,L
JR czq1d
czq1n:
LD A,B
SUB L
JR NC,czq1d
NEG
LD L,A
LD A,C
XOR 0x80
LD C,A
LD A,L
czq1d:
LD (82),A
LD A,C
LD (83),A
EXX
LD A,C
czk6a:
ADD A,0
LD A,B
czk6b:
ADC A,0
JR NC,czk6z0
LD L,A
LD A,(HL)
JR czk6d
czr2n:
LD A,B
SUB L
JR NC,czr2w
NEG
LD B,A
LD A,C
XOR 0x80
LD C,A
JR czr2d
czk6z0:
XOR A
czk6d:
EXX
LD B,A
LD A,D
czk6s:
XOR 0
LD C,A
EXX
LD A,E
czk7a:
ADD A,0
LD A,D
czk7b:
ADC A,0
JR NC,czk7z0
LD L,A
LD A,(HL)
JR czk7d
czk7z0:
XOR A
czk7d:
EXX
LD L,A
LD A,E
czk7s:
XOR 0
XOR C
JP M,czr2n
LD A,B
ADD A,L
czr2w:
LD B,A
czr2d:
EXX
LD A,IXL
czk8a:
ADD A,0
LD A,IXH
czk8b:
ADC A,0
LD L,A
SBC A,A
AND (HL)
czk8d:
EXX
LD L,A
LD A,H
czk8s:
XOR 0
XOR C
JP M,czq2n
LD A,B
ADD A,L
JR czq2d
czq2n:
LD A,B
SUB L
JR NC,czq2d
NEG
LD L,A
LD A,C
XOR 0x80
LD C,A
LD A,L
czq2d:
LD (84),A
LD A,C
LD (85),A
EXX
LD D,0
{_xy(0x9E,0x9C,0x50,0x51,0x4A,0x4C)}{_xy(0xA1,0x9F,0x52,0x53,None,0x4F)}LD B,H
LD C,L
LD HL,(0xA2)
LD A,(0x54)
LD E,A
LD A,(0x55)
OR A
JP M,bzv56
ADD HL,DE
JR bzv57a
; (R7, size) z_hi | x_hi | y_hi (A) in 4..7: one left shift, then czvq4's >> 4 (+14 NOPs there, 0.16/iter); >= 16:
; czshl shifts left until A's top bit (the old one-to-three unrolled steps)
bzv57s:
CP 4
JR C,czvq12
CP 8
JR NC,czvq4
ADD HL,HL
SLA E
RL D
SLA C
RL B
czvq4:
LD A,E
AND 0xF0
OR D
RRCA
RRCA
RRCA
RRCA
LD E,A
LD A,C
AND 0xF0
OR B
RRCA
RRCA
RRCA
RRCA
LD C,A
LD A,L
AND 0xF0
OR H
RRCA
RRCA
RRCA
RRCA
LD L,A
LD D,0
LD B,D
JR czsh9
czvq12:
SRL D
RR E
SRL B
RR C
SRL H
RR L
SRL A
JR NZ,czvq12
JR czsh9
bzv56:
SBC HL,DE
JR C,bzv140
LD A,H
OR A
JR NZ,bzv57a
LD A,L
CP 4
JR NC,bzv57a
bzv140:
LD HL,4
bzv57a:
LD DE,(0x4A)
LD A,H
OR D
OR B
JR Z,bzv60
CP 16
JR C,bzv57s
czshl:
ADD A,A
JR C,czsh0
ADD HL,HL
SLA E
RL D
SLA C
RL B
JR czshl
czsh0:
LD L,H
LD E,D
LD C,B
LD D,0
LD B,D
czsh9:
LD A,B
LD (0x4E),A
bzv60:
; H = 0 here (z fits a byte), L = Q, E = x, C = y.  log Q goes to IX for the two inline LL28s (LL61 when the
; coordinate is >= Q).  U = 0 and XX15+4 (the shifted y_hi) are left as the 6502 leaves them: both are live at
; MLOOP in the gate's last 111 iterations.
LD A,L
LD (121),A
LD B,L
LD H,HIGH(LB4_9200)
LD A,(HL)
LD IXL,A
DEC H
LD A,(HL)
LD IXH,A
LD A,E
CP B
JR NC,czxge
czx28:
OR A
JR Z,czx3
LD L,A
INC H
LD A,(HL)
SUB IXL
DEC H
LD A,(HL)
SBC A,IXH
JR NC,czx255
LD L,A
INC H
INC H
LD A,(HL)
czx3:
LD E,A
LD A,IYL
LD L,A
LD H,1
LD A,(0x4C)
RLA
JR C,czx4
LD A,E
ADD A,128
LD (HL),A
INC L
LD A,D
ADC A,0
LD (HL),A
JR czx5
czxge:
XOR A
LD (0x78),A
LD A,E
PUSH BC
CALL bzll61
POP BC
LD A,(0x78)
LD D,A
LD A,(122)
JR czx3
czx255:
LD A,255
JR czx3
; y >= Q (rare): LL61 path, D = (0x78) may be nonzero, so the general form
czyge:
CALL bzll61
LD A,(0x78)
LD D,A
LD A,(122)
LD E,A
LD A,IYL
ADD A,2
LD L,A
LD H,1
LD A,(0x4F)
OR A
JP M,czyg4
LD A,96
SUB E
LD (HL),A
INC L
LD A,0
SBC A,D
JR czyg5
czyg4:
LD A,E
ADD A,96
LD (HL),A
INC L
LD A,D
ADC A,0
czyg5:
LD (HL),A
LD B,0
LD C,L
LD D,B
JR bzv50
czy255:
LD A,255
JR czy2z
; sign(0x4F) clear, D = 0
czy4p:
LD A,96
SUB E
LD (HL),A
INC L
SBC A,A
LD (HL),A
JR czy5
czx4:
LD A,128
SUB E
LD (HL),A
INC L
LD A,0
SBC A,D
LD (HL),A
czx5:
XOR A
LD (0x78),A
LD D,A
LD A,C
CP B
JR NC,czyge
czy28:
OR A
JR Z,czy2z
LD L,A
LD H,HIGH(LB4_9200)
LD A,(HL)
SUB IXL
DEC H
LD A,(HL)
SBC A,IXH
JR NC,czy255
LD L,A
INC H
INC H
LD A,(HL)
czy2z:
; D = 0 on every path into here
LD E,A
LD A,IYL
ADD A,2
LD L,A
LD H,1
LD A,(0x4F)
RLA
JR NC,czy4p
LD A,E
ADD A,96
LD (HL),A
INC L
LD A,D
ADC A,D
LD (HL),A
czy5:
LD B,D
LD C,L
bzv50:
LD A,IYL
ADD A,4
LD IYL,A
LD A,IYH
ADC A,6
LD E,A
JR C,bzv72
dzv50a:
CP 0
JP C,bzv48
SCF
bzv72:
; (size) CNT (IYL) is not stored: no reader before DOEXP / the next LL9 rewrite it (dead-store census)
LD A,IYH
LD (0x7F),A
PUSH DE
CALL bzxt16
POP DE
@J  LB4_B298
; (size) bzlogk: L = A; if non-zero, A = logL hi, L = lo (H = the log page, kept): the 12 per-ship log patches
; (LL48's nine, the face loop's three; 0.11 calls/iter each), +~8 NOPs a patch, 6 bytes less a patch
bzlogk:
LD L,A
OR A
RET Z
LD A,(HL)
DEC H
LD L,(HL)
INC H
RET
; czv51 = LL51 for the vertex loop: XX12 = XX16 . XX15 by logs, with XX16's logs patched in per ship.
; log x in BC, log y in DE, log z in IX; H = alogh page; the shadow set keeps the signs (D' E' H'), R (B'), S (C').
; bzll61 = LL61: R (and U) = 256*A/Q for A >= Q, by halving A until A < Q, LL28, and doubling back.
bzll61:
LD HL,121
LD C,(HL)
INC C
DEC C
JR Z,bzll84
LD B,0
bzl63:
SRL A
INC B
CP C
JR NC,bzl63
@C LB4_A81B
LD HL,0x78
bzl64:
ADD A,A
RL (HL)
JP M,bzll84
DJNZ bzl64
LD (122),A
RET
bzll84:
LD A,50
LD (122),A
LD (0x78),A
RET''')

# ---------------- LL91..LL88: XX18 rotation and the face visibility loop ----------------
def fml(q):
    """FMLTU: A = A*q/256 by logs (0 if either is 0).  q a register other than C, D, H, L.  Uses C, D (D=0 after)."""
    z=_u('z'); d=_u('d')
    return f'''OR A
JR Z,{d}
LD L,A
LD A,{q}
OR A
JR Z,{d}
LD H,HIGH(LB4_9200)
LD C,(HL)
DEC H
LD D,(HL)
INC H
LD L,A
LD A,(HL)
ADD A,C
DEC H
LD A,(HL)
ADC A,D
LD D,0
JR NC,{z}
LD L,A
INC H
INC H
LD A,(HL)
JR {d}
{z}:
XOR A
{d}:
'''
def _l38(res):
    """LL38 on registers: R = IXL, S = IXH, Q = B, sign in A (already XORed with S) -> A = result."""
    n=_u('n'); s=_u('s')
    return f'''JP M,{n}
LD A,B
ADD A,IXL
JR {s}
{n}:
LD A,IXL
SUB B
JR NC,{s}
NEG
LD L,A
LD A,IXH
XOR 0x80
LD IXH,A
LD A,L
{s}:
'''
def _cp(pairs): return ''.join(f'LD A,({s})\nLD ({d}),A\n' for d,s in pairs)
def _ovl(rq,qa,sa,sq):
    """one LL38 of LL94 on memory operands: R = IYH, S = (sq), Q = (qa), sign (sa) -> A, S in IXH; overflow -> bzfov
    (the body is the subroutine bzovl, 0.2 calls/iter x 3: bzfov drops its return address)"""
    assert rq=='IYH'
    return f'''LD A,({sq})
LD IXH,A
LD A,({qa})
LD B,A
LD A,({sa})
CALL bzovl
'''
_OVLB='''bzovl:
XOR IXH
JP M,bzovn
LD A,B
ADD A,IYH
JR C,bzfov
RET
bzovn:
LD A,IYH
SUB B
RET NC
NEG
LD B,A
LD A,IXH
XOR 0x80
LD IXH,A
LD A,B
RET
'''
O('B4',0xAC9E,0xAE93,f'''LD A,C
LD (0x7F),A
CALL bzcp6
@C LB4_A865
LD A,(0x50)
LD (0x64),A
LD HL,(0x51)
LD (0x66),HL
LD HL,(0x53)
LD (0x69),HL
LD A,(0x55)
LD (0x6C),A
LD HL,(0x36)
PUSH HL
LD DE,4
ADD HL,DE
LD C,(HL)
LD E,13
ADD HL,DE
LD B,(HL)
POP HL
ADD HL,BC
LD (0x3A),HL
LD BC,0
LD E,B
LD A,(0x7F)
CP 4
JP C,bzf86
; ---- XX17 >= 4: XX15 is XX18 for every face, so its logs and signs are patched in once (czfa/czfb/czfs) and
; each face costs three log products (face normal x |XX18|) and two LL38s.  BC walks the face table, H = logL
; page, D = alogh page; the shadow set holds fb (B'), S (C'), R (D') and HL' = &XX2[face].  IY = the last
; visible face (+1), 0 if none: XX15 = XX18 and the XX12 leftovers are rebuilt from it at the end.
LD H,HIGH(LB4_9200)
LD A,(100)
CALL bzlogk
czfl00:
LD (czfa0+1),A
LD A,L
LD (czfb0+1),A
LD A,(102)
LD (czfs0+1),A
LD A,(103)
CALL bzlogk
czfl01:
LD (czfa1+1),A
LD A,L
LD (czfb1+1),A
LD A,(105)
LD (czfs1+1),A
LD A,(106)
CALL bzlogk
czfl02:
LD (czfa2+1),A
LD A,L
LD (czfb2+1),A
LD A,(108)
LD (czfs2+1),A
LD A,(0x8D)
LD (czfxx4+1),A
LD A,(0x8E)
ADD A,3
RRCA
RRCA
AND 0x3F
JR NZ,czfq1
INC A
czfq1:
ADD A,0x14
LD (czfend+1),A
LD BC,(0x3A)
LD D,HIGH(LB4_9300)
EXX
LD HL,0x14
EXX
czfl:
LD A,(BC)
INC BC
EXX
LD B,A
AND 0x1F
czfxx4:
CP 0
JP C,czfinv
EXX
LD A,(BC)
INC BC
OR A
JR Z,czfd0
LD L,A
LD A,(HL)
czfa0:
ADD A,0
DEC H
LD A,(HL)
INC H
czfb0:
ADC A,0
JR NC,czfz0
LD E,A
LD A,(DE)
JR czfd0
czfz0:
XOR A
czfd0:
EXX
LD D,A
LD A,B
czfs0:
XOR 0
LD C,A
EXX
LD A,(BC)
INC BC
OR A
JR Z,czfe1x
LD L,A
LD A,(HL)
czfa1:
ADD A,0
DEC H
LD A,(HL)
INC H
czfb1:
ADC A,0
JR NC,czfe1x
LD E,A
LD A,(DE)
czfd1:
EXX
LD E,A
LD A,B
ADD A,A
czfs1:
XOR 0
XOR C
JP M,czfn1
LD A,D
ADD A,E
LD D,A
JR czfe1
czfn1:
LD A,D
SUB E
JR NC,czfw1
NEG
LD D,A
LD A,C
XOR 0x80
LD C,A
JR czfe1
czfw1:
LD D,A
czfe1:
EXX
czfe1x:
LD A,(BC)
INC BC
OR A
JR Z,czfd2
LD L,A
LD A,(HL)
czfa2:
ADD A,0
DEC H
LD A,(HL)
INC H
czfb2:
ADC A,0
JR NC,czfz2
LD E,A
LD A,(DE)
czfd2:
EXX
LD E,A
LD A,B
ADD A,A
ADD A,A
czfs2:
XOR 0
XOR C
JP M,czfn2
LD A,D
ADD A,E
LD D,A
czfe2:
LD A,C
czfe2a:
ADD A,A
SBC A,A
AND D
czfst:
LD (HL),A
czfnx:
INC L
LD A,L
czfend:
CP 0
EXX
JP C,czfl
JR czfx
czfz2:
XOR A
JR czfd2
czfn2:
LD A,D
SUB E
JR NC,czfw2
NEG
LD D,A
LD A,C
XOR 0x80
LD C,A
JR czfe2a
czfw2:
LD D,A
JR czfe2
czfinv:
LD (HL),255
LD A,255
LD (0x1DD5),A
EXX
INC BC
INC BC
INC BC
EXX
JR czfnx
czfx:
DEC BC
DEC BC
DEC BC
DEC BC
LD A,(BC)
LD (0x51),A
LD HL,czfxx4+1
AND 0x1F
CP (HL)
JR C,czfxs
czfxf:
INC BC
LD A,(BC)
LD (0x50),A
CALL bzcp6
czfx1:
EXX
LD A,L
EXX
SUB 0x14
ADD A,A
ADD A,A
LD E,A
LD BC,0
LD D,B
SCF
JP LB4_AE93
czfxs:
EXX
LD A,L
EXX
SUB 0x14
LD D,A
czfxs1:
DEC D
JR Z,czfx1
DEC BC
DEC BC
DEC BC
DEC BC
LD A,(BC)
AND 0x1F
CP (HL)
JR C,czfxs1
JR czfxf
bzf86:
LD HL,(0x3A)
ADD HL,DE
LD A,(0x8D)
LD C,A
LD A,(HL)
LD (0x51),A
AND 0x1F
CP C
JR NC,bzf87
LD A,E
RRCA
RRCA
AND 0x3F
LD C,A
ADD A,0x14
LD L,A
LD H,0
LD (HL),255
LD A,255
LD (0x1DD5),A
LD A,E
ADD A,4
LD E,A
JP bzf88
bzf87:
LD A,(0x51)
ADD A,A
LD (0x53),A
ADD A,A
LD (0x55),A
INC HL
LD A,(HL)
LD (0x50),A
INC HL
LD A,(HL)
LD (0x52),A
INC HL
LD A,(HL)
LD (0x54),A
INC E
INC E
INC E
LD A,(0x7F)
LD C,A
CP 4
JR C,bzf92
CALL bzcp6
JP bzf89
; XX15..XX15+5 = XX12 (LL9's head, the face loop's last visible face and its XX17 < 4 path)
bzcp6:
LD A,(0x64)
LD (0x4A),A
LD HL,(0x66)
LD (0x4B),HL
LD HL,(0x69)
LD (0x4D),HL
LD A,(0x6C)
LD (0x4F),A
RET
; FMLTU A*B/256 for the face loop's XX17 < 4 path (0.2 faces/iter x 3)
bzfmlb:
{fml('B')}RET
{_OVLB}bzfov:
POP HL
LD HL,0x64
SRL (HL)
LD L,0x6A
SRL (HL)
LD L,0x67
SRL (HL)
LD C,1
bzf92:
LD A,(0x50)
LD H,A
LD A,(0x52)
LD L,A
LD A,(0x54)
INC C
bzf93:
DEC C
JR Z,bzf94
SRL H
SRL L
SRL A
JR bzf93
bzf94:
LD C,0xFF
LD IYH,A
LD A,H
LD (0x4A),A
LD A,L
LD (0x4C),A
{_ovl('IYH',0x6A,0x6C,0x55)}LD (0x4E),A
LD A,IXH
LD (0x4F),A
LD A,(0x4A)
LD IYH,A
{_ovl('IYH',0x64,0x66,0x51)}LD (0x4A),A
LD A,IXH
LD (0x4B),A
LD A,(0x4C)
LD IYH,A
{_ovl('IYH',0x67,0x69,0x53)}LD (0x4C),A
LD A,IXH
LD (0x4D),A
; (size) Q R S are not stored here: bzf89 rewrites all three before anything reads them
bzf89:
LD A,(0x50)
LD B,A
LD A,(0x4A)
CALL bzfmlb
LD IXL,A
LD A,(0x51)
LD HL,0x4B
XOR (HL)
LD IXH,A
LD A,(0x52)
LD B,A
LD A,(0x4C)
CALL bzfmlb
LD B,A
LD A,(0x53)
LD HL,0x4D
XOR (HL)
XOR IXH
{_l38(0)}LD IXL,A
LD A,(0x54)
LD B,A
LD A,(0x4E)
CALL bzfmlb
LD B,A
LD (121),A
LD A,(0x4F)
LD HL,0x55
XOR (HL)
XOR IXH
{_l38(0)}LD L,A
LD A,E
RRCA
RRCA
AND 0x3F
LD C,A
ADD A,0x14
LD H,0
LD B,L
LD L,A
LD A,IXH
OR A
LD A,B
JP M,bzf8a
XOR A
bzf8a:
LD (HL),A
LD B,0
INC E
bzf88:
LD A,(0x8E)
LD L,A
LD A,E
CP L
JP C,bzf86
SCF''')

# ---------------- PIX1 / PIXEL2 (dust): MU8K inline; H_STAR / H_STAROFF record-mode paths inline ----------------
# pxpat writes the pxr slot (LB4_8929): RET (201) in record mode, NOP (0) outside it.  In record mode H_STAR only
# stores R_SY / R_SX / R_SS (low memory), so no far call is needed; outside it the far H_STAR / H_STAROFF run.
# (PIX1/PIXEL2: the M stardust loop owns them now; 40_logic's overrides stand)
_PIX=('''LB4_890B:
LD (6),A
LD B,A
AND 0x80
LD (124),A
LD HL,123
XOR (HL)
JP M,bzpxk
LD A,(122)
LD HL,12
ADD A,(HL)
LD C,A
LD A,(123)
ADC A,B
LD HL,124
OR (HL)
JR bzpxst
bzpxk:
LD A,(122)
LD HL,12
SUB (HL)
LD C,A
JR Z,bzpxkz
LD A,(123)
SBC A,B
JP P,bzpxkb
bzpxka:
LD HL,124
XOR (HL)
JR bzpxst
bzpxkz:
LD A,(123)
SUB B
CP 0x81
JR NC,bzpxka
bzpxkb:
LD A,B
XOR 0x80
LD B,A
LD A,(12)
LD HL,122
SUB (HL)
LD C,A
LD A,B
LD HL,123
SBC A,(HL)
LD HL,124
XOR (HL)
bzpxst:
LD (63),A
LD A,C
LD HL,0x0BDF
ADD HL,DE
LD (HL),A
LD B,0
LD A,(LB4_8929)
OR A
LD A,C
RET NZ
JR bzpx2
LB4_8929:
DB 201
LB4_892A:
bzpx2:
LD A,(74)
OR A
JP P,bzpx21
XOR 127
INC A
bzpx21:
XOR 128
LD C,A
LD A,(75)
OR A
JP P,bzpx23
AND 127
CP 96
JR NC,bzpxoff
CPL
ADD A,1
LD (124),A
CPL
ADC A,97
JR bzpxs2
bzpx23:
CP 96
JR NC,bzpxoff
LD (124),A
CPL
ADD A,97
bzpxs2:
LD B,A
LD A,(LB4_8929)
OR A
LD A,B
LD B,0
@J Z LM_2838
LD H,0x11
LD L,E
LD (HL),A
LD HL,0x0FE5
ADD HL,DE
LD (HL),C
LD HL,0x0FD0
ADD HL,DE
LD A,(0x82)
LD C,A
CP 80
LD A,2
JR NC,bzpxs3
INC A
bzpxs3:
LD (HL),A
CCF
RET
bzpxoff:
LD A,(LB4_8929)
OR A
@J Z LM_285F
XOR A
LD HL,0x0FD0
ADD HL,DE
LD (HL),A
SCF
RET
''')

# ---------------- seg0 pack: B4 leaves called mostly from M, placed with SCR1 (B4:8100) so they share M's segment
# (no far call).  Their own 6502 ranges are skipped.  DORND, cntr, FAROF/FAROF2 and PIX1/PIXEL2.
# (seg0 pack dropped: with the partitioner it bound the M stardust into one oversized unit)

# ---------------- DVID3B2: K(4) = (A P+1 P) / z (INWK+6..8), Y = E the binary exponent ----------------
# Numerator normalised into P+2 (64..127) with P+1 in B; denominator to 8 bits in H; quotient by restoring
# division with the 254 sentinel kept inverted in D (the Z80 carry after CP/SUB is the inverted quotient bit).
# DVID3B2: K(4) = (A P+1 P) / z (INWK+6..8), Y = E the binary exponent (0 on exit, as the 6502 leaves it).
# Numerator normalised into 64..127 (A) with P+1 in B; denominator to 8 bits; the 8 quotient bits by an
# unrolled restoring division (carry = NOT bit, collected in L and complemented).  T is kept in IYL; the
# 6502's P+1/P+2/Q/R/S/T leftovers are dead (overwritten before MLOOP).  X (C) is kept.
# (speed) czdvh: the entry with (P+1 P) already in HL (PROJ, which has just stored it there: 5 NOPs a call)
O('B4',0x9487,0x953C,'''LB4_949F:
LD HL,(12)
czdvh:
LD E,A
LD A,(0xA4)
XOR E
AND 0x80
LD IYL,A
LD A,E
LD E,0xF9
LD B,H
AND 0x7F
JR NZ,czCDv9
OR H
JP M,czCDv9b
LD A,L
OR 1
LD B,A
LD A,H
LD E,1
CP 64
JR NC,czCDv14
CP 16
JR NC,dzdv2
czCDvl:
SLA B
RLA
SLA B
RLA
INC E
INC E
CP 16
JR C,czCDvl
dzdv2:
CP 32
JR NC,dzdv3
SLA B
RLA
INC E
dzdv3:
SLA B
RLA
INC E
czCDv14:
LD IYH,A
LD A,(0xA4)
AND 0x7F
JR NZ,czCDv6a
LD A,(0xA3)
OR A
JP M,czCDv14z
LD H,A
LD A,(0xA2)
OR 1
LD L,A
XOR A
czCDv6:
DEC E
SLA L
RL H
RL A
JR Z,czCDv6
JR czCDv6b0
czCDv14z:
DEC E
JR czCDv9q
czCDv9b:
RRA
LD E,0
JR czCDv14
czCDv9:
CP 64
JR NC,czCDv14
CP 16
JR NC,dzdv2
JR czCDvl
czCDo1:
SUB B
SET 6,L
JR czCDr1
czCDo2:
SUB B
SET 5,L
JR czCDr2
czCDo3:
SUB B
SET 4,L
JR czCDr3
czCDo4:
SUB B
SET 3,L
JR czCDr4
czCDo5:
SUB B
SET 2,L
JR czCDr5
czCDo6:
SUB B
SET 1,L
JR czCDr6
czCDv6a:
LD HL,(0xA2)
czCDv6b0:
SRL A
JR Z,czCDv6c
czCDv6b:
RR H
INC E
SRL A
JR NZ,czCDv6b
czCDv6c:
LD A,H
RRA
czCDv9q:
LD B,A
LD L,0
LD A,IYH
ADD A,A
CP B
JR C,czCDq0
SUB B
SET 7,L
czCDq0:
ADD A,A
JR C,czCDo1
CP B
JR C,czCDq1
SUB B
SET 6,L
czCDq1:
czCDr1:
ADD A,A
JR C,czCDo2
CP B
JR C,czCDq2
SUB B
SET 5,L
czCDq2:
czCDr2:
ADD A,A
JR C,czCDo3
CP B
JR C,czCDq3
SUB B
SET 4,L
czCDq3:
czCDr3:
ADD A,A
JR C,czCDo4
CP B
JR C,czCDq4
SUB B
SET 3,L
czCDq4:
czCDr4:
ADD A,A
JR C,czCDo5
CP B
JR C,czCDq5
SUB B
SET 2,L
czCDq5:
czCDr5:
ADD A,A
JR C,czCDo6
CP B
JR C,czCDq6
SUB B
SET 1,L
czCDq6:
czCDr6:
ADD A,A
JR C,czCDo7
CP B
JR C,czCDc7
czCDq7:
czCDo7:
INC L
czCDc7:
XOR A
LD B,A
LD (0x57),A
LD (0x58),A
BIT 7,E
JR Z,czCDv12
LD A,L
LD H,B
LD L,B
LD D,B
czCDvl8:
ADD A,A
RL L
RL H
RL D
INC E
JR NZ,czCDvl8
LD (0x56),A
LD (0x57),HL
LD A,IYL
OR D
LD (0x59),A
LD D,0
RET
czCDv12:
LD A,E
OR A
LD A,L
JR Z,czCDv13
czCDvl10:
SRL A
DEC E
JR NZ,czCDvl10
czCDv13:
LD (0x56),A
LD A,IYL
LD (0x59),A
RET
''')

# LL17/LL15/LL21/ll91 (AA97-AACA): XX16 = the orientation vectors (rows reordered), each entry normalised by
# LL28 against Q = 197 (log 197 a build-time constant, in IX), XX18 = XX1.  (size) R/Q are not left as the 6502 leaves
# them (dead: the gate's and the sessions' dead-store census); widget, X and Y are dead.
# (size) the 18-byte XX16 copy as three LDIRs, XX18 = XX1 as one: +~50 NOPs a call (0.12 calls/iter), -50 bytes
O('B4',0xAC32,0xAC61,'''LD HL,0xB1
LD DE,0x24
LD BC,6
LDIR
LD L,0xAB
LD C,6
LDIR
LD L,0xA5
LD C,6
LDIR
LD IX,'''+str(snapbyte('B4',0x9100+197)*256+snapbyte('B4',0x9200+197))+'''
; (size) the nine entries (52, 50 .. 36) by a loop, DE = the entry: +~10 NOPs an entry (0.12 calls/iter), ~290 bytes less
LD DE,52
czt_l:
LD A,(DE)
RLA
INC E
LD A,(DE)
RLA
DEC E
CP 197
JR NC,czt_f
OR A
JR Z,czt_d
LD L,A
LD H,HIGH(LB4_9200)
LD A,(HL)
SUB IXL
DEC H
LD A,(HL)
SBC A,IXH
JR NC,czt_f
LD L,A
INC H
INC H
LD A,(HL)
JR czt_d
czt_f:
LD A,255
czt_d:
LD (DE),A
DEC E
DEC E
LD A,E
CP 34
JR NZ,czt_l
LD HL,0x9C
LD E,0x64
LD C,9
LDIR
LD C,0xFF''')

# PROJ (9B3F-9B77) with PLS6 inline as czpls6: K3 = 128 + x/z, K4 = 96 - y/z (DVID3B2 native).  (R7, size) y < 0
# shares y >= 0's tail (czpjt, +3 NOPs a call there, 0.53/iter).  Exits as the
# 6502's: C set with A = (K+3 & &7F) | K+2 (off) or A = 0, X = K+1 (K+1 >= 4); C clear with A = K4+1, X = K+1.
O('B4',0x9C56,0x9C8E,'''LD HL,(0x9C)
LD (12),HL
LD A,(0x9E)
CALL czdvh
LD HL,(0x58)
LD A,H
ADD A,A
JR C,czpjn
OR L
JR NZ,czCPSk
LD HL,(0x56)
LD A,H
LD C,A
CP 4
JR NC,czCPS4
czpjp:
LD DE,0x0080
ADD HL,DE
LD (0x14),HL
LD HL,(0x9F)
LD (12),HL
LD A,(0xA1)
XOR 0x80
CALL czdvh
LD HL,(0x58)
LD A,H
ADD A,A
JR C,czpjm
OR L
JR NZ,czCPSk
LD HL,(0x56)
LD A,H
LD C,A
CP 4
JR NC,czCPS4
czpjt:
LD DE,0x0060
ADD HL,DE
LD (0x22),HL
LD E,D
LD A,H
OR A
RET
czpjn:
OR L
JR NZ,czCPSk
LD HL,(0x56)
LD A,H
LD C,A
CP 4
JR NC,czCPS4
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
LD C,A
JR czpjp
czpjm:
OR L
JR NZ,czCPSk
LD HL,(0x56)
LD A,H
LD C,A
CP 4
JR NC,czCPS4
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
LD C,A
JR czpjt
czCPSk:
LD A,H
AND 0x7F
OR L
JR czCPS21
czCPS4:
XOR A
czCPS21:
LD HL,0x58
SCF
RET''')
# MAL1's JSR PLUT (M:3223): PLUT does nothing but LDX VIEW when VIEW = 0 (the front view, nearly always in
# flight), so test it here, in MAL1's segment, and make the far call only for the other views.  X = VIEW and
# A = 0 (= QQ11, which MAL1 just tested) as the 6502 leaves them.
O('M',0x3223,0x3226,'''LD A,(0x877)
LD C,A
OR A
JR Z,g4s_plut0
@C LB4_B901
g4s_plut0:''')
