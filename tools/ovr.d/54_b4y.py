# Native Z80 for B4, round 3 (label prefix dz): the compass chain and other leftovers.

# SPS1 (A3F1-A400): K3 = the planet's coordinates (K%+1,2 / 4,5 / 7,8) as magnitude and sign (SPS3 x3), fused
# with TAS2: the magnitudes go straight into TAS2's registers (HL, BC, DE; W in IX) and its loop; only the sign
# bytes are stored here (TAS2 stores the shifted magnitudes).  X and Y are dead (TAS2 rewrites C and E).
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
LD A,L
OR C
OR E
OR 1
LD IXL,A
LD A,H
OR B
OR D
LD IXH,A
JP bzta1''')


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
_dzs2t='dzs2t:\n'+''.join('DB '+','.join(str(_dzdv4(2*i)[0]) for i in range(j,j+16))+'\n' for j in range(0,128,16))
O('B4',0x9A32,0x9A84,'''ADD A,A
LD E,0
RR E
RRCA
LD HL,dzs2t
LD C,A
ADD HL,BC
LD A,20
LD (121),A
LD A,(HL)
OR A
LD (12),A
LD C,A
BIT 7,E
JR Z,dzsp1
LD E,0xFF
CPL
INC A
LD C,A
RET
dzsp1:
LD E,0
RET
'''+_dzs2t+'''LB4_9A5D:
LD HL,0x425
LD DE,0x14
LD BC,9
LDIR
LD C,0xFF
LD D,B
@C LB4_A3B9
LB4_9A60:
LD A,(0x4A)
CALL LB4_9A32
LD A,C
ADC A,0xC3
LD (0x0C82),A
LD A,(0x4B)
CALL LB4_9A32
LD A,C
LD (0x7C),A
CCF
LD A,0xCC
SBC A,C
LD (0x0C83),A
LD A,(0x4C)
LD C,A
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
@J NZ LB4_AB74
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
LD L,A
LD H,1
LD (HL),255
INC HL
LD (HL),255
LD HL,(0xA2)
LD A,L
SRL H
RRA
SRL H
RRA
SRL H
RRA
LD (0x7C),A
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

# DOT / ddot (89CB-8A96): the compass dot XORed straight into the CPC screen (bzcpc from SCAN), SC/SCH kept in
# BBC layout as the 6502 leaves them.  ddot: A = screen row, X = C = the dt* column index; ends Y = E = the last
# row (mod 8), ddn = 0, carry = that row's bit 0.  dot9 recomputes the carry of the 6502's CMP #214.
refs['B4'].add(0x8ACD)
O('B4',0x89BA,0x8A85,'''@ACC set 4 -
LD A,(0x0C82)
LD (0x4A),A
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
LD (0x4B),A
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
LD HL,0x4B
DEC (HL)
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
@ACC clr 4 -
LD A,9
RET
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
CALL dzcpc
LD IX,LB4_8ACD
ADD IX,BC
LD A,(0x0CB5)
LD D,A
dzddl:
BIT 0,E
JR NZ,dzddo
LD A,(IX-0x48)
XOR (HL)
LD (HL),A
LD A,(IX+0)
JR dzddn
dzddo:
LD A,(IX-0x24)
XOR (HL)
LD (HL),A
LD A,(IX+0x24)
dzddn:
OR A
JR Z,dzddz
LD (0x0CAC),A
INC L
XOR (HL)
LD (HL),A
DEC L
dzddz:
DEC D
JR Z,dzdd9
DEC E
JP P,dzddu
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
dzcpc:
ADD A,A
ADD A,A
ADD A,A
LD B,A
LD A,H
RRCA
RRCA
RRCA
LD H,A
AND 0x1F
ADD A,0x38
ADD A,B
LD B,A
LD A,L
RRCA
RRCA
RRCA
AND 0x1F
LD L,A
LD A,H
AND 0xE0
OR L
LD L,A
LD H,B
LD B,0
RET''')

# cntr/cnt2/BUMP/REDU (94B5-94CC): carry kept (the 6502 code never touches it).
# (cntr has no caller in the port: dropped)
O('B4',0x953C,0x9553)

# DVIDT (A7CC-A7F3): (P+1 P) = (A P) / |Q| by 16 restoring steps (the dividend's sign bit dropped, as the 6502's
# ASL P/ROL P+1 does); the quotient bits go in inverted (carry after CP/SUB) and are complemented at the end.
# A = P OR T, X = 0, carry 0; Q = |Q| and T stored.  Two steps a pass of a D-counted loop (DEC D keeps the
# carry for the next RLA): 19 bytes, not 112, for ~32 NOPs a call (0.22 calls/iter).
O('B4',0xA785,0xA7AC,'''LD (13),A
LD HL,121
XOR (HL)
AND 0x80
LD (124),A
LD C,A
LD A,(HL)
AND 0x7F
LD (HL),A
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
LD L,A
LD A,H
CPL
LD H,A
LD (12),HL
LD A,L
OR C
LD BC,0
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
LD C,A
LD B,A
INC B
LD HL,0x14
dzee30:
LD (HL),255
INC L
DJNZ dzee30
LD C,B
LD HL,0x8D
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
LD E,0
LD A,(0x6B)
INC A
DEC A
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
INC A
DEC A
JR NZ,dzl90
LD (0x67),HL
LD (0x64),DE
LD A,B
LD (0x6A),A
LD A,0
LD B,A
LD D,A
LD E,A''')

# ---------------- LOIN/LOINQ (823F-8851): the Elite line, drawn straight into the CPC screen ----------------
# The 6502 keeps SC/SCH (the BBC cell base, minus 248 in the DOWN variant) and steps them; here HL is the CPC byte
# address and SC/SCH are rebuilt at the exit from it (BBC base = &4000 + 8 * (row*64 + col), which is the CPC
# address's low 11 bits times 8).  S runs in D, the step (Q or P) in E, the count (X) in C, STPY's mask R in B.
# The 6502's two carry-in quirks (DOWN with R = 0, RIGHT starting on line 0: its first S update adds 1) are kept.
def _dzlog(a,b,lab):
    # A = alogh[log a - log b], 255 if a >= b in logs (a != 0); uses the shadow set
    return f"""EXX
LD A,({b})
LD C,A
LD A,({a})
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
JR NC,{lab}
INC H
INC H
LD A,(HL)
{lab}:
EXX
"""
def _dzup(nxt):
    return f"""LD A,H
SUB 8
LD H,A
CP 0x40
JR NC,{nxt}
ADD A,0x40
LD H,A
LD A,L
SUB 64
LD L,A
JR NC,{nxt}
DEC H
"""
def _dzdn(nxt):
    return f"""LD A,H
ADD A,8
LD H,A
CP 0x80
JR C,{nxt}
SUB 0x40
LD H,A
LD A,L
ADD A,64
LD L,A
JR NC,{nxt}
INC H
"""
def _dzstpx(v,ystep):
    # phases 0..3 (pixel masks SMC'd at dzLm{v}{k}+1), entries dzLp{v}{k} (plot) and dzLx{v}{k} (no plot)
    t=''
    for k in range(4):
        nx=f'dzLp{v}{k+1}' if k<3 else f'dzLy{v}'
        t+=f"""dzLp{v}{k}:
dzLm{v}{k}:
LD A,0
XOR (HL)
LD (HL),A
dzLx{v}{k}:
"""
        if k<3:
            t+=f"""DEC C
JP Z,dzLe{v}
LD A,D
ADD A,E
LD D,A
JR NC,{nx}
"""+ystep(nx)
        else:
            t+=f"""LD A,D
ADD A,E
LD D,A
JR NC,{nx}
"""+ystep(nx)+f"""{nx}:
DEC C
JP Z,dzLe{v}
INC HL
JP dzLp{v}0
"""
    return t
def _dzmasks(v):
    return ''.join(f"LD A,B\nAND {m}\nLD (dzLm{v}{k}+1),A\n" for k,m in enumerate(('0x88','0x44','0x22','0x11')))
def _dzentry(v,p0,x0):
    return f"""LD A,(0x0C22)
OR A
LD A,(122)
JR NZ,dzLs{v}
DEC C
OR A
JP Z,{p0}
DEC A
JP Z,dzLp{v}1
DEC A
JP Z,dzLp{v}2
JP dzLp{v}3
dzLs{v}:
OR A
JP Z,{x0}
DEC A
JP Z,dzLx{v}1
DEC A
JP Z,dzLx{v}2
JP dzLx{v}3
"""
_dzt="""LD A,E
LD (0x7E),A
@ACC set 6 -
CALL LB4_825D
@ACC clr 6 -
LD A,(0x7E)
LD E,A
INC E
DEC E
LD A,9
RET
"""
_dzt2="""LD A,128
LD (123),A
XOR A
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
JR C,dzLb1
LD A,0xFF
LD (0x0C22),A
EX DE,HL
LD (0x4A),HL
LD (0x4C),DE
dzLb1:
LD A,L
AND 3
LD (122),A
LD A,(121)
OR A
JR Z,dzLb2
"""+_dzlog(121,12,'dzLg1')+"""dzLb2:
LD (121),A
LD A,(0x11)
LD B,A
LD A,D
CP H
CALL dzLxy
LD A,(12)
INC A
LD C,A
LD A,(121)
LD E,A
LD D,128
JP NC,dzLdown
"""+_dzmasks('u')+_dzentry('u','dzLpu0','dzLxu0')+_dzstpx('u',_dzup)+"""dzLeu:
LD A,H
RRCA
RRCA
RRCA
AND 7
LD E,A
CALL dzLsc
dzLfin:
LD (0x0A),HL
LD A,D
LD (123),A
LD B,0
LD D,B
RET
dzLdown:
"""+_dzmasks('d')+_dzentry('d','dzLd0p','dzLd0x')+"""dzLd0p:
LD A,(dzLmd0+1)
XOR (HL)
LD (HL),A
dzLd0x:
DEC C
JP Z,dzLed
LD A,D
SCF
ADC A,E
LD D,A
JP NC,dzLpd1
"""+_dzdn('dzLpd1')+"""JP dzLpd1
"""+_dzstpx('d',_dzdn)+"""dzLed:
LD A,H
RRCA
RRCA
RRCA
AND 7
OR 0xF8
LD E,A
CALL dzLsc
LD BC,0xFF08
ADD HL,BC
LD C,0
JP dzLfin
dzLsc:
LD A,H
AND 7
LD H,A
ADD HL,HL
ADD HL,HL
ADD HL,HL
LD A,H
OR 0x40
LD H,A
RET
dzLxy:
PUSH AF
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
OR 0x40
LD H,A
POP AF
RET
dzLstpy:
LD A,H
CP D
JR NC,dzLc1
LD A,0xFF
LD (0x0C22),A
EX DE,HL
LD (0x4A),HL
LD (0x4C),DE
dzLc1:
LD A,L
AND 3
LD B,0x88
JR Z,dzLc3
dzLc2:
RRC B
DEC A
JR NZ,dzLc2
dzLc3:
LD A,B
LD (122),A
LD A,(12)
OR A
JR Z,dzLc4
"""+_dzlog(12,121,'dzLg2')+"""LD (12),A
dzLc4:
LD A,(0x11)
LD (dzLcr+1),A
LD (dzLcl+1),A
LD (dzLcr0+1),A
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
JP Z,dzLq0
INC A
LD C,A
LD A,(12)
LD E,A
JP C,dzLleft
LD A,D
CP 129
JR NZ,dzLc6
DEC D
LD A,(0x0C22)
OR A
JR NZ,dzLr0x
DEC C
LD A,B
dzLcr0:
AND 0
XOR (HL)
LD (HL),A
dzLr0x:
DEC C
JP Z,dzLey
"""+_dzup('dzLr0s')+"""dzLr0s:
LD A,D
SCF
ADC A,E
LD D,A
JR NC,dzLrp
RRC B
JR NC,dzLrp
INC HL
JR dzLrp
dzLc6:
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
RRC B
JR NC,dzLrp
INC HL
JP dzLrp
dzLleft:
LD D,128
LD A,(0x0C22)
OR A
JR NZ,dzLlx
DEC C
dzLlp:
LD A,B
dzLcl:
AND 0
XOR (HL)
LD (HL),A
dzLlx:
DEC C
JR Z,dzLey
"""+_dzup('dzLls')+"""dzLls:
LD A,D
ADD A,E
LD D,A
JR NC,dzLlp
RLC B
JR NC,dzLlp
DEC HL
JP dzLlp
dzLey:
LD A,B
LD (122),A
JP dzLeu
dzLq0:
LD C,A
LD A,(0x4B)
LD E,A
CALL dzLsc
LD (0x0A),HL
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

# WPLS2-reset / WPLS (9DD4-9DFB): LSP=1, LSX2=&FF (flags as LDA #&FF via DEC 0); WPLS walks the sun line heap
# LSO+191..LSO+1 with a falling pointer, unrolled by two (191 is odd: enter at the second half), carry kept
# (INC/DEC tests), Y=E exact at every HLOIN2 call (HLOIN2 keeps Y); HL rebuilt from E after the call.
O('B4',0x9DA7,0x9DB2,'''LD A,1
LD (93),A
DEC A
DEC A
LD (2174),A
LB4_9DB0:
RET
LB4_9DB1:
LD A,(212)
INC A
DEC A
RET M
LD HL,(64)
LD (62),HL
LD HL,0x0B3D
LD E,191
JR bwpl2b
bwpl2a:
LD A,(HL)
INC A
DEC A
JR NZ,bwpl2ca
bwpl2na:
DEC HL
DEC E
bwpl2b:
LD A,(HL)
INC A
DEC A
JR NZ,bwpl2cb
bwpl2nb:
DEC HL
DEC E
JR NZ,bwpl2a
DEC E
LD HL,212
LD (HL),E
RET
bwpl2ca:
@C LM_3822
EX AF,AF'
LD HL,0x0A7E
ADD HL,DE
EX AF,AF'
JR bwpl2na
bwpl2cb:
@C LM_3822
EX AF,AF'
LD HL,0x0A7E
ADD HL,DE
EX AF,AF'
JR bwpl2nb''')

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
LD (13),A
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
# sun branch).  ls_fix and ls_seed stay compiled.  Then the native lv_rot / lv_ll (52_b4light).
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
LD C,0xFF
LD D,B
LD A,0x80
LD (LB4_BE4A),A
LB4_BBFF:
@C LB4_BD52
@J  LB4_BD26''')
