# Native Z80 for B4, round 3 (label prefix dz): the compass chain and other leftovers.

# SPS1 (A3F1-A400): K3 = the planet's coordinates (K%+1,2 / 4,5 / 7,8) as magnitude and sign (SPS3 x3), fused
# with TAS2: the magnitudes go straight into TAS2's registers (HL, BC, DE; W in IX) and its loop; only the sign
# bytes are stored here (TAS2 stores the shifted magnitudes).  (R7) W is TAS2's own code (bzta0).  X and Y are dead (TAS2 rewrites C and E).
O('B4',0xA3AA,0xA3B9,'''LD HL,(0x401)
LD A,H
AND 0x80
LD (0x16),A
XOR H
LD H,A
LD BC,(0x404)
LD A,B
AND 0x80
LD (0x19),A
XOR B
LD B,A
LD DE,(0x407)
LD A,D
AND 0x80
LD (0x1C),A
XOR D
LD D,A
JP bzta0''')


# SPS2/SPS4/SP1/SP2 (99A5-99F7): the compass dot position.  SPS2: X = +-(2|A|)/20 by DVID4 (P), Y = 0 or &FF,
# carry = DVID4's.  SPS4 (copy the station's coordinates to K3, then TAS2) has no caller in the port: dropped.
# DVID4 (Q = 20) by a table made here from the 6502's code and log tables: dzs2t[|A| & 127] = P; the carry is always 0 for Q = 20 (asserted); R is dead.
def _dzb4(a):
    it=cover['B4'][a]; return it.bytes[a-it.addr]
def _dzdv4(a,q=20):
    p=0; c=0
    if a>=q:
        c=a>>7; p=(a<<1)&255; a=(c)&255; c=0
        for k in range(8):
            c=1 if a>=q else 0
            if c: a-=q
            nc=p>>7; p=((p<<1)|c)&255; c=nc
            if k<7: nc=a>>7; a=((a<<1)|c)&255; c=nc
    else: c=0
    if a==0: return p,c
    lg=lambda x:_dzb4(0x9100+x); ll=lambda x:_dzb4(0x9200+x)
    c=1 if ll(a)>=ll(q) else 0
    r=lg(a)-lg(q)-(1-c)
    c=1 if r>=0 else 0
    return p,c
assert all(_dzdv4(2*i)[1]==0 for i in range(128))
# (size) the quotient depends only on |A| >> 1 (it is |A| / 10 rounded down): 64 entries; Y = E = the sign (0 / &FF),
# carry clear (OR A), the other flags dead (both callers reload A from X)
assert all(_dzdv4(4*j)[0]==_dzdv4(4*j+2)[0] for j in range(64))
_dzs2t='dzs2t:\n'+''.join('DB '+','.join(str(_dzdv4(4*i)[0]) for i in range(j,j+16))+'\n' for j in range(0,64,16))
O('B4',0x9A32,0x9A84,'''LD E,A
AND 0x7F
SRL A
LD HL,dzs2t
LD C,A
ADD HL,BC
LD A,20
LD (121),A
LD A,(HL)
OR A
LD C,A
BIT 7,E
LD E,0
RET Z
DEC E
CPL
INC A
LD C,A
RET
'''+_dzs2t+'''LB4_9A5D:
LD HL,0x425
LD DE,0x14
LD BC,9
LDIR
LD D,B
@C LB4_A3B9
LB4_9A60:
; (speed) SPS2 (9A32) in line at both calls: no CALL/RET (8 NOPs a call, 2 an iteration)
LD A,(0x4A)
LD E,A
AND 0x7F
SRL A
LD HL,dzs2t
LD C,A
ADD HL,BC
LD A,20
LD (121),A
LD A,(HL)
OR A
LD C,A
BIT 7,E
LD E,0
JR Z,dzs2x1
DEC E
CPL
INC A
LD C,A
dzs2x1:
LD A,C
ADC A,0xC3
LD (0x0C82),A
LD A,(0x4B)
LD E,A
AND 0x7F
SRL A
LD HL,dzs2t
LD C,A
ADD HL,BC
LD A,20
LD (121),A
LD A,(HL)
OR A
LD C,A
BIT 7,E
LD E,0
JR Z,dzs2x2
DEC E
CPL
INC A
LD C,A
dzs2x2:
LD A,C
LD (0x7C),A
CCF
LD A,0xCC
SBC A,C
LD (0x0C83),A
LD A,(0x4C)
OR A
LD A,0x0F
JP P,dzsp2
LD A,0x0C
dzsp2:
LD (0x2F00),A''')

# LL9 head (A9DC-A9F7) and EE28/LL14/EE51/LL10/LL13 (AA22-AA97).  The explosion set-up between them (A9F7-AA22)
# stays compiled.  Carry is kept where the 6502 keeps it (BIT/RES/INC/DEC only: the sign tests
# too, as EE51's RTS hands LL9's entry carry to EE55's first DORND); X = C and Y = E as the 6502.
refs['M'].add(0x37C0)
O('B4',0xAB77,0xAB92,'''LD A,(0x85)
LD C,A
BIT 7,A
@J NZ LB4_9C99
EX AF,AF'
LD HL,LM_37C0
ADD HL,BC
EX AF,AF'
LD A,(HL)
LD (0x11),A
LD A,31
LD (0x8D),A
LD E,0
LD A,(0xC0)
BIT 7,A
@J NZ LB4_ABD0
LD A,(0xBB)
BIT 5,A
@J NZ LB4_ABBD
BIT 7,A
@J Z LB4_ABBD
LD A,0x20''')
O('B4',0xABBD,0xAC32,'''LD A,(0xA4)
BIT 7,A
JR Z,LB4_ABDE
LB4_ABC1:
LD A,(0xBB)
BIT 5,A
JR Z,LB4_ABD0
RES 3,A
LD (0xBB),A
INC A
DEC A
@J  LB4_984F
LB4_ABD0:
LD A,(0xBB)
BIT 3,A
JR NZ,dzee1
LD A,8
RET
dzee1:
RES 3,A
LD (0xBB),A
INC A
DEC A
@J  LB4_B597
dzl14:
SCF
JR LB4_ABC1
LB4_ABDE:
LD A,(0xA3)
CP 192
JR NC,dzl14
LD HL,0xA2
LD A,(0x9C)
CP (HL)
INC L
LD A,(0x9D)
SBC A,(HL)
JR NC,dzl14
DEC L
LD A,(0x9F)
CP (HL)
INC L
LD A,(0xA0)
SBC A,(HL)
JR NC,dzl14
LD E,6
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
LD C,A
; the gun vertex's XX3 entry marked &FF, &FF: H_EE31 reads it when the ship fires at us (bit 6 of XX1+31) and
; draws no beam if parts 6/7 left it unprojected (logicB4 R5 dropped these stores as dead: the census missed the
; rare firing-with-hidden-gun case, and a stale entry drew a beam the BBC does not: sessions s00592 s00629 ...)
LD L,A
LD H,1
LD (HL),255
INC HL
LD (HL),255
; (size) T is not made: never read (dead-store census)
LD HL,(0xA2)
LD A,L
SRL H
RRA
SRL H
RRA
SRL H
RRA
LD L,A
LD A,H
CP 2
JR NC,dzl13
RRA
LD A,L
RRA
SRL A
SRL A
SRL A
LD (0x8D),A
@J  LB4_AC32
dzl13:
LD E,13
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
LD HL,0xA3
CP (HL)
@J NC LB4_AC32
LD A,(0xBB)
AND 0x20
@J NZ LB4_AC32
@J  LB4_A7BF''')

# (R6) ddot steps up a character row by SCAN's bzrow (50_b4: plain CALL, one segment).
# (R6) DOT's Y1 = COMY is not stored: dead at every snapshot, and the dead-store census (gate and docked sessions,
# all code) records no reader (ddot takes the row in A).
# DOT / ddot (89CB-8A96): the compass dot XORed straight into the CPC screen (bzcpc from SCAN), SC/SCH kept in
# BBC layout as the 6502 leaves them.  ddot: A = screen row, X = C = the dt* column index; ends Y = E = the last
# row (mod 8), ddn = 0, carry = that row's bit 0.  dot9 recomputes the carry of the 6502's CMP #214.
# (size) its own dot bytes: dt0E, dt0O, dt1E, dt1O for the two classes DOT draws (7 and 8: index &1C..&23), 8 apart
# (was IX into the 216 bytes of fixed dt tables, B4 &8A85, which go: SCAN builds its dots from bzdt, 50_b4)
_dzdt='dzdt_t:\nDB '+','.join(str(snapbyte('B4',_b+0x1C+_j)) for _b in (0x8A85,0x8AA9,0x8ACD,0x8AF1) for _j in range(8))+'\n'
O('B4',0x89BA,0x8A85,'''@ACC set 4 -
LD A,(0x0C82)
CP 186
JR NC,dzdt1
LD A,186
dzdt1:
CP 205
JR C,dzdt2
LD A,204
dzdt2:
LD (0x0CC5),A
AND 3
LD C,A
LD A,(0x0C83)
CP 195
JR NC,dzdt3
LD A,195
dzdt3:
CP 214
JR C,dzdt4
LD A,213
dzdt4:
LD (0x0CB4),A
LD A,(0x2F00)
LD (0x11),A
OR A
JR Z,dzdt9
CP 0x0F
JR NZ,dzdt5
LD A,C
OR 0x1C
LD C,A
LD A,2
LD (0x0CB5),A
JR dzdt6
dzdt5:
LD A,C
OR 0x20
LD C,A
LD A,1
LD (0x0CB5),A
dzdt6:
LD A,(0x0CB4)
CALL LB4_8A19
dzdtx:
@ACC clr 4 -
LD A,9
RET
dzdt9:
LD A,(0x0C83)
CP 195
JR NC,dzdt7
LD A,195
dzdt7:
CP 214
CCF
JR dzdtx
LB4_8A19:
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
JR NC,dzdd0
INC H
dzdd0:
LD (0x0A),HL
LD A,E
AND 7
LD E,A
CALL bzqcpd
LD IX,dzdt_t-0x1C
ADD IX,BC
LD A,(0x0CB5)
LD D,A
dzddl:
BIT 0,E
JR NZ,dzddo
LD A,(IX+0)
XOR (HL)
LD (HL),A
LD A,(IX+16)
JR dzddn
dzddo:
LD A,(IX+8)
XOR (HL)
LD (HL),A
LD A,(IX+24)
dzddn:
OR A
JR Z,dzddz
INC L
XOR (HL)
LD (HL),A
DEC L
dzddz:
DEC D
JR Z,dzdd9
DEC E
JP P,dzddu
CALL bzrow
JR dzddl
dzddu:
LD A,H
SUB 8
LD H,A
JR dzddl
dzdd9:
XOR A
LD (0x0CB5),A
LD A,E
RRA
RET
;-
'''+_dzdt)

# cntr/cnt2/BUMP/REDU (94B5-94CC): carry kept (the 6502 code never touches it).
# (cntr has no caller in the port: dropped)
O('B4',0x953C,0x9553)

# DVIDT (A7CC-A7F3): (P+1 P) = (A P) / |Q| by 16 restoring steps (the dividend's sign bit dropped, as the 6502's
# ASL P/ROL P+1 does); the quotient bits go in inverted (carry after CP/SUB) and are complemented at the end.
# A = P OR T, X = 0, carry 0; (size) the 6502's leftovers (P+1 P), Q = |Q| and T are not stored (dead: the gate's
# and the sessions' dead-store census).  Two steps a pass of a D-counted loop (DEC D keeps the
# carry for the next RLA): 19 bytes, not 112, for ~32 NOPs a call (0.22 calls/iter).
O('B4',0xA785,0xA7AC,'''LD (13),A
LD HL,121
XOR (HL)
AND 0x80
LD C,A
LD A,(HL)
AND 0x7F
LD B,A
LD HL,(12)
ADD HL,HL
XOR A
LD D,8
dvidt1:
'''+'RLA\nCP B\nJR C,$+3\nSUB B\nADC HL,HL\n'*2+'''DEC D
JR NZ,dvidt1
LD A,L
CPL
OR C
RET''')

# LL41/EE29/LL90 (AACA-AB07): XX2 all visible for an exploding ship, else XX20 and the XX18 scaling loop with
# XX18+3/4, +0/1 and +6 in HL, DE, B (XX18+7 is not written back, as the 6502).  Carry as the 6502 leaves it.
O('B4',0xAC61,0xAC9E,'''LD A,255
LD (0x23),A
LD E,12
LD A,(0xBB)
BIT 5,A
JR Z,dzee29
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
SRL A
SRL A
LD B,A
INC B
LD HL,0x14
dzee30:
LD (HL),255
INC L
DJNZ dzee30
LD C,B
LD L,0x8D
LD (HL),B
LD A,255
@J  LB4_AE93
dzee29:
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
INC A
DEC A
@J Z LB4_AE93
LD (0x8E),A
LD E,18
LD HL,(0x36)
ADD HL,DE
LD C,(HL)
LD A,(0x6B)
OR A
JR Z,LB4_AC9E
LD HL,(0x6A)
LD B,L
LD HL,(0x67)
LD DE,(0x64)
dzl90:
INC C
SRL H
RR L
SRL D
RR E
SRL A
RR B
OR A
JR NZ,dzl90
LD (0x67),HL
LD (0x64),DE
LD A,B
LD (0x6A),A''')

# ---------------- LOIN/LOINQ (823F-8851): the Elite line, drawn straight into the CPC screen ----------------
# The 6502 keeps SC/SCH (the BBC cell base, minus 248 in the DOWN variant) and steps them; here HL is the CPC byte
# address, and (size) SC/SCH, S and R are not left at the exit (dead: nothing reads them before writing them).  S runs in D, the step (Q or P) in E, the count (X) in C, STPY's mask R in B.
# The 6502's two carry-in quirks (DOWN with R = 0, RIGHT starting on line 0: its first S update adds 1) are kept.
def _dzlog(a,b,lab):
    # A = alogh[log a - log b], 255 if a >= b in logs (a != 0); uses the shadow set (body: dzlg)
    return f"""EXX
LD A,({b})
LD C,A
LD A,({a})
CALL dzlg
EXX
"""
# One pixel row up (H in &40-&7F; dzLst below steps either way): the step leaves &40-&7F exactly when bit 6 stays set (up: &38-&3F
# wraps, down: &80-&87); a wrap moves H back by &40 with the L step's borrow / carry folded into one SBC / ADC.
def _dzup(nxt):
    return f"""LD A,H
SUB 8
LD H,A
BIT 6,A
JR NZ,{nxt}
LD A,L
SUB 64
LD L,A
LD A,H
SBC A,0xC0
LD H,A
"""
_dzt="""LD A,E
LD (0x7E),A
CALL zacc_set6
CALL LB4_825D
CALL zacc_clr6
LD A,(0x7E)
LD E,A
INC E
DEC E
LD A,9
RET
"""
_dzt2="""XOR A
LD (0x0C22),A
LD HL,(0x4A)
LD DE,(0x4C)
LD A,E
SUB L
JR NC,dzLa1
NEG
dzLa1:
LD (12),A
LD B,A
LD A,D
SUB H
JR NC,dzLa2
NEG
dzLa2:
LD (121),A
CP B
JP NC,dzLstpy
LD A,L
CP E
CALL NC,dzLswp
LD A,(121)
OR A
JR Z,dzLb2
"""+_dzlog(121,12,'dzLg1')+"""dzLb2:
LD (121),A
LD A,(0x11)
LD (dzLc+1),A
dzLm1:
LD A,D
CP H
CALL dzLxy
LD A,(12)
INC A
LD C,A
LD A,(121)
LD E,A
LD D,128
JR NC,dzLdown
LD A,0xF8
JR dzLud
; DOWN from phase 0 (R = 0): the 6502's first S step adds 1: S = 129 (as RIGHT's), or 128 if the line ends
; before that step (no SWAP, P = 1)
dzLdown:
BIT 7,B
JR Z,dzLd1
INC D
dzLd1:
LD A,(0x0C22)
OR A
JR NZ,dzLd2
LD A,C
SUB 2
JR NZ,dzLd2
LD D,128
dzLd2:
LD A,8
; (size) one loop for UP and DOWN: the row step dzLst's H delta (dzLs1: &F8 up, 8 down) says which; the exit
; tests it too (the steep loop's exit dzLey is always up)
dzLud:
LD (dzLs1+1),A
LD A,(0x0C22)
OR A
JR NZ,dzLs
DEC C
dzLp:
LD A,B
dzLc:
AND 0
XOR (HL)
LD (HL),A
dzLs:
RRC B
JR C,dzL3
DEC C
JR Z,dzLe
LD A,D
ADD A,E
LD D,A
JR NC,dzLp
CALL dzLst
JR dzLp
dzL3:
LD A,D
ADD A,E
LD D,A
CALL C,dzLst
DEC C
JR Z,dzLe
INC HL
JR dzLp
dzLe:
LD A,(dzLs1+1)
ADD A,A
JR NC,dzLed
; (size) Y = E as the 6502 leaves it (BOX's tail call hands it on); SC, S (and R at the steep exit) are not made:
; nothing reads them before they are written again (the gate's and the sessions' dead-store census, live masks)
dzLeu:
LD A,H
RRCA
RRCA
RRCA
AND 7
dzLe1:
LD E,A
LD B,0
LD D,B
RET
dzLed:
LD A,H
RRCA
RRCA
RRCA
AND 7
OR 0xF8
JR dzLe1
; SWAP = &FF, the end points exchanged
dzLswp:
LD A,0xFF
LD (0x0C22),A
EX DE,HL
LD (0x4A),HL
LD (0x4C),DE
RET
; one pixel row up (dzLs1 = &F8, as _dzup) or down (8: bit 6 clear at &80-&87, H -= &40 with the L carry)
dzLst:
LD A,H
dzLs1:
ADD A,8
LD H,A
BIT 6,A
RET NZ
LD A,(dzLs1+1)
ADD A,A
LD A,L
JR C,dzLsw
ADD A,64
LD L,A
LD A,H
ADC A,0xC0
LD H,A
RET
dzLsw:
SUB 64
LD L,A
LD A,H
SBC A,0xC0
LD H,A
RET
dzlg:
LD L,A
LD B,A
LD H,HIGH(LB4_9200)
LD A,(HL)
LD L,C
SUB (HL)
DEC H
LD L,B
LD A,(HL)
LD L,C
SBC A,(HL)
LD L,A
LD A,255
RET NC
INC H
INC H
LD A,(HL)
RET
; dzLxy: HL = the CPC address of (L, H), B = the pixel mask for L AND 3 (&88 rotated right); F kept
dzLxy:
PUSH AF
LD A,L
AND 3
LD B,0x88
JR Z,dzLx1
dzLx0:
RRC B
DEC A
JR NZ,dzLx0
dzLx1:
LD A,H
AND 0x18
RLCA
RLCA
RLCA
SRL L
SRL L
OR L
LD L,A
LD A,H
RLCA
RLCA
RLCA
AND 0x3F
OR 0x40+ZS3H
LD H,A
POP AF
RET
dzLstpy:
LD A,H
CP D
CALL C,dzLswp
LD A,(12)
OR A
JR Z,dzLc4
"""+_dzlog(12,121,'dzLg2')+"""LD (12),A
dzLc4:
LD A,(0x11)
LD (dzLcr+1),A
LD A,E
CP L
PUSH AF
LD A,H
AND 7
PUSH AF
CALL dzLxy
POP AF
LD D,128
JR NZ,dzLc5
INC D
dzLc5:
POP AF
LD A,(121)
INC A
DEC A
JR Z,dzLq0
INC A
LD C,A
LD A,(12)
LD E,A
JR C,dzLleft
; one loop for RIGHT and LEFT: the mask's rotation (RRC B / RLC B) and byte step (INC HL / DEC HL) patched per line
LD A,0x08
LD (dzLro+1),A
LD A,0x23
LD (dzLri),A
; RIGHT from line 0 (D = 129): the 6502's first S step adds 1, which S = 129 does in the plain loop (same sum
; and carry: 128 + 1 cannot carry), unless the line ends before that step (no SWAP, Q = 1): S = 128 then
LD A,(0x0C22)
OR A
JR NZ,dzLrx
DEC C
LD A,C
DEC A
JR NZ,dzLrp
LD D,128
JR dzLrp
dzLleft:
XOR A
LD (dzLro+1),A
LD A,0x2B
LD (dzLri),A
LD D,128
LD A,(0x0C22)
OR A
JR NZ,dzLrx
DEC C
dzLrp:
LD A,B
dzLcr:
AND 0
XOR (HL)
LD (HL),A
dzLrx:
DEC C
JR Z,dzLey
"""+_dzup('dzLrs')+"""dzLrs:
LD A,D
ADD A,E
LD D,A
JR NC,dzLrp
dzLro:
RRC B
JR NC,dzLrp
dzLri:
INC HL
JR dzLrp
dzLey:
JP dzLeu
dzLq0:
LD C,A
LD A,(0x4B)
LD E,A
LD B,0
LD D,B
RET
"""
O('B4',0x823F,0x8255,_dzt)
O('B4',0x825D,0x8851,_dzt2)

# PLANET (9B82-9BC5): the glue around PROJ, DVID3B2, WPLS2 and CIRCLE.  X and Y are not touched (as the 6502).
# CIRCLE is called raw (not @C): H_CIRC (60_frame.py) drops this return address with POP HL, which is only right
# for a near call, and a raw reference makes kzpart bind CIRCLE's unit to this one (same segment) whatever the layout.
O('B4',0x9C99,0x9CDC,'''LD A,0xAF
LD (0x11),A
LD A,(0xA4)
CP 48
@J NC LB4_9C8E
LD HL,0xA3
OR (HL)
@J Z LB4_9C8E
@C LB4_9C56
@J C LB4_9C8E
LD A,0x60
LD (13),A
XOR A
LD (12),A
@C LB4_949F
LD A,(0x57)
OR A
JR Z,dzpl82
LD A,248
LD (0x56),A
dzpl82:
LD A,(0x85)
SRL A
@J C LB4_9CE4
@C LB4_9D6A
CALL LB4_9CF0
RET C
LD A,(0x57)
OR A
RET NZ
LD A,(0x85)
CP 128
RET''')

# WPLS2-reset (9DD4-9DFB): LSP=1, LSX2=&FF (flags as LDA #&FF via DEC 0).  WPLS (9DB1) has no caller in the port
# (PL2 and PLF3M3 treat it as the RTS it is for the sun): dropped.
O('B4',0x9DA7,0x9DB2,'''LD A,1
LD (93),A
DEC A
DEC A
LD (2174),A
LB4_9DB0:
RET''')

# CHKON/PL31 (9E2C-9E69, with the RTS stubs PLS3/4/5): carry set = off screen.  X = K4 - K (low) when PL31 gets
# that far, as the 6502; Y kept.
O('B4',0x9DB3,0x9DF0,'''LD HL,(0x14)
LD A,(0x56)
LD B,A
ADD A,L
LD A,H
ADC A,0
JP M,LB4_9DEB
LD A,L
SUB B
LD A,H
SBC A,0
JP M,LB4_9DCB
JR NZ,LB4_9DEB
LB4_9DCB:
LD HL,(0x22)
LD A,(0x56)
LD B,A
ADD A,L
LD A,H
ADC A,0
JP M,LB4_9DEB
LD (14),A
LD A,L
SUB B
LD C,A
LD A,H
SBC A,0
JP M,dzpl44
JR NZ,LB4_9DEB
LD A,(0x99)
LD L,A
LD A,C
CP L
LD A,0
CCF
LD B,A
RET
dzpl44:
SCF
CCF
LD B,0
RET
LB4_9DEB:
SCF
LD B,0
RET''')
# (CHKON's stubs 9DED-9DEF and PLS6 after them have no caller in the port: 99_dead.py)

# L_SUN (BBC3-BC05: ls_sun, ls_rot, ls_r0, ls_r1) with upstream's sun parking (SST with SUNPF bit 7 set takes the
# sun branch).  ls_fix and ls_seed stay compiled.  Then the native lv_rot / lv_ll (52_b4light).  ls_r0's LDIR reads
# lv_defl AND lv_defh (6 bytes from LB4_BC16): 63_data keeps them one block (XASSERT; regfix2).
for _a in (0xBE4A,0xBE4B,0xBC16,0xBE44): refs['B4'].add(_a)
O('B4',0xBBC3,0xBC05,'''LD A,(0x0842)
OR A
@J Z LB4_BC05
CP 0x81
JR Z,LB4_BBD5
CP 2
JR NZ,LB4_BBE4
LD A,(0x0CF4)
OR A
JP P,LB4_BBE4
LB4_BBD5:
LD A,(LB4_BE4A)
BIT 6,A
@J Z LB4_BC1C
LD HL,LB4_BE4B
INC (HL)
LD A,(HL)
AND 31
@J Z LB4_BC1C
LB4_BBE4:
LD A,(LB4_BE4A)
OR A
JP M,LB4_BBFF
LD HL,LB4_BC16
LD DE,LB4_BE44
LD BC,6
LDIR
LD D,B
LD A,0x80
LD (LB4_BE4A),A
LB4_BBFF:
@C LB4_BD52
@J  LB4_BD26''')
