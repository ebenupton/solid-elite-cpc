# Native Z80 for B4: the dashboard dials (DIALS, DIL, DIL2, DSEG, PZW; ADDK, whose leftovers are dead, not at all).
# DSEG writes the CPC screen directly (bzcpc from 50_b4.py: BBC SC/SCH + line -> CPC address); SC/SCH are set
# in BBC layout for each dial drawn.  The DILQ/DILC caches (&8F8F, &8F9F) stay where they are.
# The d* workspace (&0CAD-&0CC4) is not in the compared state; it is written only where read again.
# (R6) &0CC1 is never read (only &0CC2-&0CC4 are): the energy banks' stores leave it alone.
for _a in (0x8CFA,0x8D01,0x8D08,0x8F82,0x8F92): refs['B4'].add(_a)
refs['M'].add(0x2F19)
def _sh3(src): return f'LD A,({src})\nSRL A\nSRL A\nSRL A\nCALL bzqdil\n'
# DIALS: each dial's index into the DILQ/DILC caches is fixed by its position (SC), so the per-dial check of
# an unchanged dial is a colour select and two compares.  The 6502's leftovers (SC, K, T1, R, S, T, and ADDK's
# Q and XX15) are dead (COMPAS, TT17 and M% write them before reading) and are not made.
# (Grind4: ACCCON's X is set only when a segment is drawn: bzqdseg sets it if clear; the exit clears it if set)
_DIALS='''LD A,(0x84)
AND 8
LD HL,LM_2F19
AND (HL)
LD A,4
JR Z,czqe0
LD A,5
czqe0:
LD E,A
LD (czqe2+1),A
LD (czqe3+1),A
LD A,(117)
CP 33
JR C,czCQk4
LD A,32
czCQk4:
LD D,A
CP 28
LD A,1
JR C,czCQl3
LD A,E
czCQl3:
LD HL,LB4_8F92+8
CP (HL)
JR NZ,czCQc2
LD A,(LB4_8F82+8)
CP D
JR Z,czCQn1
czCQc2:
LD HL,29088
LD (0x0A),HL
LD A,28
LD (0x0CC0),A
LD A,E
LD (0x0CBE),A
LD A,1
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn1:
LD HL,(71)
LD A,L
gm1a:
CP 0
JR NZ,gm1s
LD A,H
gm1b:
CP 0
g4s_drm1:
JR Z,czCQn5
gm1s:
LD A,L
LD (gm1a+1),A
LD A,H
LD (gm1b+1),A
LD A,L
SRL A
LD B,A
LD A,H
OR A
LD A,15
JP M,czCQdr1
SUB B
JR czCQdr2
czCQdr1:
ADD A,B
czCQdr2:
CP 31
JR C,czCQk6
LD A,30
czCQk6:
LD D,A
LD A,(LB4_8F82+9)
CP D
JR Z,czCQn5
LD HL,29600
LD (0x0A),HL
LD A,D
CALL bzqdil2
czCQn5:
LD HL,(0x42)
LD A,L
gm2a:
CP 0
JR NZ,gm2s
LD A,H
gm2b:
CP 0
g4s_drm2:
JR Z,czCQn7
gm2s:
LD A,L
LD (gm2a+1),A
LD A,H
LD (gm2b+1),A
OR A
JR Z,czCQdp1
ADD A,A
DEC A
czCQdp1:
LD B,A
LD A,L
OR A
LD A,15
JP M,czCQdp2
ADD A,B
CP 31
JR C,czCQk8
LD A,30
JR czCQk8
czCQdp2:
SUB B
czCQdp3:
CP 31
JR C,czCQk8
LD A,30
czCQk8:
LD D,A
LD A,(LB4_8F82+10)
CP D
JR Z,czCQn7
LD HL,30112
LD (0x0A),HL
LD A,D
CALL bzqdil2
czCQn7:
czqe2:
LD E,0
LD A,(0xD7)
gen:
CP 0
JR Z,czCQn21
LD (gen+1),A
SRL A
; (R9, size) the energy banks by a loop: &CC4, &CC3, &CC2 take 32 each while it lasts, the rest (or 0) goes on to
; bar 11 in A (as the 6502's four-bank split; &CC1 is never read)
LD HL,0x0CC4
LD B,3
czCQe1:
SUB 32
JR NC,czCQe2
ADD A,32
LD (HL),A
XOR A
JR czCQe3
czCQe2:
LD (HL),32
czCQe3:
DEC L
DJNZ czCQe1
czCQen6:
CP 33
JR C,czCQk12
LD A,32
czCQk12:
LD D,A
CP 6
LD A,E
JR C,czCQl11
LD A,0
czCQl11:
LD HL,LB4_8F92+11
CP (HL)
JR NZ,czCQc10
LD A,(LB4_8F82+11)
CP D
JR Z,czCQn9
czCQc10:
LD HL,30624
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,0
LD (0x0CBE),A
LD A,E
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn9:
LD A,(0x0CC2)
CP 33
JR C,czCQk16
LD A,32
czCQk16:
LD D,A
CP 6
LD A,E
JR C,czCQl15
LD A,0
czCQl15:
LD HL,LB4_8F92+12
CP (HL)
JR NZ,czCQc14
LD A,(LB4_8F82+12)
CP D
JR Z,czCQn13
czCQc14:
LD HL,31136
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,0
LD (0x0CBE),A
LD A,E
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn13:
LD A,(0x0CC3)
CP 33
JR C,czCQk20
LD A,32
czCQk20:
LD D,A
CP 6
LD A,E
JR C,czCQl19
LD A,0
czCQl19:
LD HL,LB4_8F92+13
CP (HL)
JR NZ,czCQc18
LD A,(LB4_8F82+13)
CP D
JR Z,czCQn17
czCQc18:
LD HL,31648
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,0
LD (0x0CBE),A
LD A,E
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn17:
LD A,(0x0CC4)
CP 33
JR C,czCQk24
LD A,32
czCQk24:
LD D,A
CP 6
LD A,E
JR C,czCQl23
LD A,0
czCQl23:
LD HL,LB4_8F92+14
CP (HL)
JR NZ,czCQc22
LD A,(LB4_8F82+14)
CP D
JR Z,czCQn21
czCQc22:
LD HL,32160
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,0
LD (0x0CBE),A
LD A,E
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn21:
LD A,(213)
SRL A
SRL A
SRL A
CP 33
JR C,czCQk28
LD A,32
czCQk28:
LD D,A
CP 6
LD A,E
JR C,czCQl27
LD A,0
czCQl27:
LD HL,LB4_8F92+0
CP (HL)
JR NZ,czCQc26
LD A,(LB4_8F82+0)
CP D
JR Z,czCQn25
czCQc26:
LD HL,28704
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,0
LD (0x0CBE),A
LD A,E
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn25:
LD A,(214)
SRL A
SRL A
SRL A
CP 33
JR C,czCQk32
LD A,32
czCQk32:
LD D,A
CP 6
LD A,E
JR C,czCQl31
LD A,0
czCQl31:
LD HL,LB4_8F92+1
CP (HL)
JR NZ,czCQc30
LD A,(LB4_8F82+1)
CP D
JR Z,czCQn29
czCQc30:
LD HL,29216
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,0
LD (0x0CBE),A
LD A,E
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn29:
LD A,(0x0C41)
SRL A
CP 33
JR C,czCQk36
LD A,32
czCQk36:
LD D,A
LD A,2
LD HL,LB4_8F92+2
CP (HL)
JR NZ,czCQc34
LD A,(LB4_8F82+2)
CP D
JR Z,czCQn33
czCQc34:
LD HL,29728
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,2
LD (0x0CBE),A
LD A,2
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn33:
czqe3:
LD E,0
LD A,(2164)
SRL A
SRL A
SRL A
CP 33
JR C,czCQk40
LD A,32
czCQk40:
LD D,A
CP 22
LD A,1
JR C,czCQl39
LD A,E
czCQl39:
LD HL,LB4_8F92+3
CP (HL)
JR NZ,czCQc38
LD A,(LB4_8F82+3)
CP D
JR Z,czCQn37
czCQc38:
LD HL,30240
LD (0x0A),HL
LD A,22
LD (0x0CC0),A
LD A,E
LD (0x0CBE),A
LD A,1
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn37:
LD A,(2169)
SRL A
SRL A
SRL A
CP 33
JR C,czCQk44
LD A,32
czCQk44:
LD D,A
CP 22
LD A,1
JR C,czCQl43
LD A,E
czCQl43:
LD HL,LB4_8F92+4
CP (HL)
JR NZ,czCQc42
LD A,(LB4_8F82+4)
CP D
JR Z,czCQn41
czCQc42:
LD HL,30752
LD (0x0A),HL
LD A,22
LD (0x0CC0),A
LD A,E
LD (0x0CBE),A
LD A,1
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn41:
LD A,(3105)
SRL A
SRL A
SRL A
CP 33
JR C,czCQk48
LD A,32
czCQk48:
LD D,A
LD A,3
LD HL,LB4_8F92+5
CP (HL)
JR NZ,czCQc46
LD A,(LB4_8F82+5)
CP D
JR Z,czCQn45
czCQc46:
LD HL,31264
LD (0x0A),HL
LD A,240
LD (0x0CC0),A
LD A,3
LD (0x0CBE),A
LD A,3
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn45:
LD A,(zaccv)
AND 4
JR Z,czCQn45z
@ACC clr 4 BC
czCQn45z:
@J  czCYcomp
bzqdxi:
LD HL,(0x0A)
LD A,H
AND 0x0E
RRCA
BIT 7,L
JR Z,bzqdxi1
OR 8
bzqdxi1:
LD C,A
LD B,0
RET
bzqdil:
CP 33
JR C,bzqdl0
LD A,32
bzqdl0:
LD (0x0CB0),A
LD D,A
CALL bzqdxi
LD A,(0x0CC0)
LD B,A
LD A,D
CP B
LD A,(0x0CBE)
JR NC,bzqdl2
LD A,(0x0CBF)
; (R9, size) bzqdil and bzqdil2 share the span and the fall into bzqdseg.  The colour (E for bzqdseg) is stored
; and &CB1 / &CAF set before the length compare (workspace that only bzqdseg reads); ADD HL,BC and LD keep the Z
; of CP (HL).  A changed colour or an unset cache (&FF) is the full span: C = 0 and A = 32 - k make &CAD = 0,
; &CAE = 8 through the span code.  k (the span's round-up) is 3 for bzqdil, 5 for bzqdil2, in B.
bzqdl2:
LD B,0
LD HL,LB4_8F92
ADD HL,BC
LD E,A
CP (HL)
LD (HL),A
LD HL,LB4_8F82
ADD HL,BC
LD A,2
LD (0x0CB1),A
LD A,0
LD (0x0CAF),A
LD B,3
LD A,(HL)
JR NZ,bzqdfu
JR bzqdcm
bzqdil2:
LD (0x0CAF),A
LD D,A
ADD A,2
LD (0x0CB0),A
CALL bzqdxi
LD A,1
LD (0x0CB1),A
LD E,6
LD HL,LB4_8F82
ADD HL,BC
LD B,5
LD A,(HL)
CP 0xFF
JR Z,bzqdfu
bzqdcm:
CP D
RET Z
; (the span: &CAD = min(old, new) >> 2, &CAE = (max + k) >> 2; C = min, A = max)
LD C,D
JR NC,bzqdq1
LD C,A
LD A,D
JR bzqdq1
bzqdfu:
LD C,0
LD A,32
SUB B
bzqdq1:
LD (HL),D
ADD A,B
RRCA
RRCA
AND 0x3F
LD (0x0CAE),A
LD A,C
RRCA
RRCA
AND 0x3F
LD (0x0CAD),A
; (size) the 6502's SCH += 2 at DIL's exit is not made: every bar sets SC first, and COMPAS's DOT after the bars
; sets it too, so the leftover is dead (as &CB2, the segment count: bzqdseg takes the line count from &CB1)
bzqdseg:
LD A,(zaccv)
AND 4
CALL Z,g4s_dtsb
LD D,0
LD HL,LB4_8CFA
ADD HL,DE
LD A,(HL)
LD IXL,A
LD HL,LB4_8D01
ADD HL,DE
LD A,(HL)
LD IXH,A
LD A,(0x0CB0)
LD B,A
AND 3
LD E,A
LD HL,LB4_8D08
ADD HL,DE
LD A,(HL)
LD IYL,A
LD A,B
RRCA
RRCA
AND 0x3F
LD IYH,A
LD A,(0x0CAF)
LD B,A
AND 3
LD E,A
LD HL,LB4_8D08
ADD HL,DE
LD A,(HL)
CPL
LD (0x0CB9),A
LD A,B
RRCA
RRCA
AND 0x3F
LD (0x0CB8),A
LD HL,(0x0A)
LD A,(0x0CB1)
CALL bzqcpd
LD A,(0x0CAD)
LD C,A
ADD A,L
LD L,A
bzqdsl:
LD A,(0x0CAE)
LD B,A
LD A,C
CP B
JR NC,bzqds9
LD A,IYH
CP C
LD A,0xFF
JR Z,bzqdsq
JR NC,bzqdsb
XOR A
JR bzqdsb
bzqdsq:
LD A,IYL
bzqdsb:
LD B,A
LD A,(0x0CB8)
CP C
JR C,bzqdsk
LD A,0
JR NZ,bzqdsk0
LD A,(0x0CB9)
AND B
bzqdsk0:
LD B,A
bzqdsk:
LD A,B
AND IXL
LD D,A
LD A,B
AND IXH
LD E,A
LD A,(0x0CB1)
RRCA
LD B,H
LD A,H
JR NC,bzqdse
LD (HL),E
ADD A,8
LD H,A
LD (HL),D
ADD A,8
LD H,A
LD (HL),E
ADD A,8
LD H,A
LD (HL),D
ADD A,8
LD H,A
LD (HL),E
LD H,B
INC L
INC C
JR bzqdsl
bzqdse:
LD (HL),D
ADD A,8
LD H,A
LD (HL),E
ADD A,8
LD H,A
LD (HL),D
LD H,B
INC L
INC C
JR bzqdsl
bzqds9:
RET
bzqcpd:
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
ADD A,0x38+ZS3H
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
RET'''
# Grind4: an unchanged bar is found by its length alone.  DILC = f(DILQ, flash colour E) holds after every DIALS
# for each bar, so when the length equals DILQ and E is the one of the last pass the colour test cannot fail: a
# length compare comes first (JR Z to the next bar).  When E changes (flashing), g4s_dfix zeroes those JR offsets
# for one full pass (the colour tests as before) and restores them on the next call with the same E.
# g4s_dle = E (fast), E|&80 (a full pass was just made with this E), &FF at start (the first pass is a full one).
import re as _re
_g4dj=[]
_g4pat=_re.compile(r'(czCQk\d+:\n)LD D,A\n((?:[^\n]*\n){0,6}?LD HL,LB4_8F92\+(\d+)\nCP \(HL\)\nJR NZ,czCQc\d+\n'
                   r'LD A,\(LB4_8F82\+\3\)\nCP D\nJR Z,(czCQn\d+)\n)')
def _g4bar(m):
    i=int(m.group(3)); body=m.group(2); nxt=m.group(4)
    if 'LD A,E' in body:
        _g4dj.append((i,nxt)); jr=f'g4s_dj{i}:\nJR Z,{nxt}\n'
    else: jr=f'JR Z,{nxt}\n'
    # (size) the colour/length check after a changed length is dropped: bzqdil makes the same test itself (an
    # unchanged bar is not redrawn); only g4s_dfix's full passes (the flash colour E changed) pay for it
    return f'{m.group(1)}LD D,A\nLD HL,LB4_8F82+{i}\nCP (HL)\n{jr}'
_DIALS,_g4n=_g4pat.subn(_g4bar,_DIALS)
assert _g4n==11 and len(_g4dj)==9, (_g4n,_g4dj)
# (warm) each bar's source byte is cached in its own CP operand (gr<i>): an unchanged source skips the bar before
# its shifts, clamp and DILQ compare (9 NOPs, was 18-24, 1/iter for each of the ten bars).  Sound because DILQ =
# length(cached source) after every pass: a changed source updates the cache and then takes the length path.
# g4s_dfix's full passes turn these JRs off too (g4s_dr<i>), as the first pass does for the unset caches.
_g4dr=[]
_rawpat=_re.compile(r'LD A,\((\w+)\)\n((?:SRL A\n)*)CP 33\nJR C,(czCQk\d+)\nLD A,32\n\3:\nLD D,A\nLD HL,LB4_8F82\+(\d+)\nCP \(HL\)\n(g4s_dj\d+:\n)?JR Z,(czCQn\d+)\n')
def _raw(m):
    src,srl,k,i,dj,nxt=m.groups(); i=int(i)
    _g4dr.append((i,nxt))
    clamp='' if srl.count('SRL')>=3 else f'CP 33\nJR C,{k}\nLD A,32\n'   # (A <= 31 after three shifts)
    return (f'LD A,({src})\ngr{i}:\nCP 0\ng4s_dr{i}:\nJR Z,{nxt}\nLD (gr{i}+1),A\n{srl}{clamp}{k}:\n'
            f'LD D,A\nLD HL,LB4_8F82+{i}\nCP (HL)\n{dj or ""}JR Z,{nxt}\n')
_DIALS,_rn=_rawpat.subn(_raw,_DIALS)
assert _rn==10, _rn
# the roll and pitch markers likewise: (ALP1 ALP2) and (BET2 BET1) cached in their CP operands (gm1/gm2), 16 NOPs
# when unchanged (was ~37); their JRs are turned off with the bars' for the first pass
_g4dr+=[('m1','czCQn5'),('m2','czCQn7')]
# (R9, size) a bar whose source changed (~0.13 an iteration in all) is handed to czbar by one CALL and the data
# after it: DB (SC's high byte & 15) + 16 * shifts (0, 1, 3) + 64 * kind, then for kind 1 DB t, for kind 2 DB t, b;
# SC = &70xx + that nibble, its low byte &20 or &A0 by the nibble's bit 0 (every bar's SC: asserted).  The draw
# parameters (threshold &CC0, colours &CBE / &CBF): kind 0 (6, 0, E), kind 1 (t, E, 1), kind 2 (t, b, b).  czbar
# writes the source into the bar's gr<i> CP operand (6 bytes before its return address: CP n : JR Z : CALL) and
# leaves the clamp, the length compare and the colour test to bzqdil, which redraws only a changed colour or length
# (the length compare that skipped bzqdil, g4s_dj<i>, made the same choice: DILC = f(DILQ, E) holds after each pass,
# and in a full pass its JR was off).  SC, &CC0 and &CBE / &CBF are written when nothing is drawn too: SC is dead
# after DIALS (COMPAS's DOT sets it on both of its paths before any read) and &CBE-&CC0 are read only by bzqdil.
_czb=_re.compile(r'(?:LD \(gr(\d+)\+1\),A\n)?((?:SRL A\n)*)(?:CP 33\nJR C,czCQk\d+\nLD A,32\n)?czCQk\d+:\nLD D,A\n'
                 r'LD HL,LB4_8F82\+(\d+)\nCP \(HL\)\n(?:g4s_dj\d+:\n)?JR Z,(czCQn\d+)\nczCQc\d+:\nLD HL,(\d+)\n'
                 r'LD \(0x0A\),HL\nLD A,(\w+)\nLD \(0x0CC0\),A\nLD A,(\w+)\nLD \(0x0CBE\),A\nLD A,(\w+)\n'
                 r'LD \(0x0CBF\),A\nLD A,D\nPUSH DE\nCALL bzqdil\nPOP DE\n(czCQn\d+):\n')
def _czbr(m):
    gr,srl,i,nxt,sc,t,c0,c1,nl=m.groups(); sc=int(sc); sh=srl.count('SRL')
    assert nxt==nl and (gr is None or gr==i) and sh in (0,1,3) and sc>>12==7 and sc&255==(0xA0 if sc&256 else 0x20), m.group(0)
    fl=(sc>>8&15)+16*sh
    if (t,c0,c1)==('6','0','E'): d=''
    elif (c0,c1)==('E','1'): fl+=64; d=f'DB {t}\n'
    else:
        assert c0==c1 and c0.isdigit(); fl+=128; d=f'DB {t},{c0}\n'
    return f'CALL czbar{"" if gr else "1"}\n'+(f'ASSERT $-6==gr{gr}+1\n' if gr else '')+f'DB {fl}\n{d}{nl}:\n'
_DIALS,_czn=_czb.subn(_czbr,_DIALS)
assert _czn==11 and 'g4s_dj' not in _DIALS and 'czCQc' not in _DIALS, _czn
_DIALS+='''
czbar:
POP HL
PUSH HL
LD BC,-6
ADD HL,BC
LD (HL),A
czbar1:
POP HL
LD D,A
LD C,(HL)
INC HL
LD A,C
AND 0x0F
OR 0x70
LD (0x0B),A
RRCA
AND 0x80
OR 0x20
LD (0x0A),A
LD A,C
AND 0x30
JR Z,czb1
czb0:
SRL D
SUB 0x10
JR NZ,czb0
czb1:
LD A,6
LD B,0
BIT 6,C
JR Z,czb2
LD A,(HL)
INC HL
LD B,E
LD C,1
JR czbs
czb2:
BIT 7,C
LD C,E
JR Z,czbs
LD A,(HL)
INC HL
LD B,(HL)
INC HL
LD C,B
czbs:
LD (0x0CC0),A
LD A,B
LD (0x0CBE),A
LD A,C
LD (0x0CBF),A
PUSH HL
LD A,D
PUSH DE
CALL bzqdil
POP DE
RET
'''
_g4o='czqe0:\nLD E,A\nLD (czqe2+1),A\nLD (czqe3+1),A\n'
assert _DIALS.count(_g4o)==1
# (czqe2/czqe3's E immediates change only with E: g4s_dfix stores them)
_DIALS=_DIALS.replace(_g4o,'czqe0:\nLD E,A\nLD HL,g4s_dle\nCP (HL)\nCALL NZ,g4s_dfix\n')
# g4s_dfix zeroes the 12 JR offsets (a full pass), g4s_dfr puts them back: one loop over a table of (operand
# address, offset) triples, the offset ANDed with C = 0 or &FF (DE and BC kept for the caller)
_g4all=[(f'g4s_dr{i}',n) for i,n in _g4dr]
_DIALS+=('\ng4s_dfix:\nLD A,E\nOR 0x80\nCP (HL)\nJR Z,g4s_dfr\nLD (HL),A\nLD A,E\nLD (czqe2+1),A\nLD (czqe3+1),A\nLD A,(0xD7)\nCPL\nLD (gen+1),A\nXOR A\n'
         'JR g4s_dset\ng4s_dfr:\nLD (HL),E\nLD A,0xFF\ng4s_dset:\nPUSH BC\nPUSH DE\nLD C,A\nLD HL,g4s_tab\n'
         f'LD B,{len(_g4all)}\ng4s_dl:\nLD E,(HL)\nINC HL\nLD D,(HL)\nINC HL\nLD A,(HL)\nINC HL\nAND C\nLD (DE),A\nDJNZ g4s_dl\n'
         'POP DE\nPOP BC\nRET\n;-\ng4s_tab:\n'+''.join(f'DW {j}+1\nDB {n}-{j}-2\n' for j,n in _g4all)+
         'g4s_dle:\nDB 0xFF\ng4s_dtsb:\n@ACC set 4 -\nRET\n')
O('B4',0x8D0C,0x8F82,_DIALS)
O('B4',0x8FA2,0x9054)                 # DSEG (no caller)

# COMPAS: the compass dot is XORed away (DOT) and drawn again (SP2's JMP DOT) every frame.  The first DOT is
# deferred: when the dot it would erase is the one cached from the last real draw and the new dot is the same,
# both XORs cancel and only DOT's leftovers are produced (X1 Y1 COL from the triple, SC/SCH X Y AF cached).
# Otherwise the old dot is drawn first (COMX/COMY/COMC briefly put back), then the new one, and the cache updated.
# DOT's X1/Y1 writes before the compass sums are dead (TAS2 rewrites XX15), so the deferral is invisible.
O("B4",0x9A15,0x9A32)
O('B4',0x9A84,0x9AF9,'''czCYcfl:
LD A,0
OR A
JR Z,czCYd2
LD HL,(0x0C82)
czCYcxy:
LD DE,0xFFFF
SBC HL,DE
JR NZ,czCYd1
LD A,(0x2F00)
czCYccc:
CP 0xFF
JR NZ,czCYd1
LD (0x11),A
CP 0x0F
JR NZ,czCYd0
DEC D
czCYd0:
LD (0x4A),DE
czCYcsc:
LD HL,0
LD (0x0A),HL
czCYcvc:
LD C,0
czCYcve:
LD E,0
LD D,B
czCYcaf:
LD HL,0
PUSH HL
POP AF
RET
czCYd1:
LD HL,(0x0C82)
PUSH HL
LD A,(0x2F00)
PUSH AF
LD HL,(czCYcxy+1)
LD (0x0C82),HL
LD A,(czCYccc+1)
LD (0x2F00),A
@C LB4_89BA
POP AF
LD (0x2F00),A
POP HL
LD (0x0C82),HL
czCYd2:
@C LB4_89BA
PUSH AF
LD A,C
LD (czCYcvc+1),A
LD A,E
LD (czCYcve+1),A
POP HL
LD (czCYcaf+1),HL
PUSH HL
LD HL,(0x0A)
LD (czCYcsc+1),HL
LD HL,(0x0C82)
LD (czCYcxy+1),HL
LD A,(0x2F00)
LD (czCYccc+1),A
POP AF
RET
czCYcomp:
LD HL,(0x0C82)
LD DE,(czCYcxy+1)
SBC HL,DE
JR NZ,czCYc1
LD A,(0x2F00)
LD HL,czCYccc+1
CP (HL)
JR NZ,czCYc1
LD A,1
LD (czCYcfl+1),A
JR czCYc2
czCYc1:
XOR A
LD (czCYcfl+1),A
@C LB4_89BA
czCYc2:
LD A,(0x0850)
OR A
@J NZ LB4_9A5D
@C LB4_A3AA
@J  LB4_9A60''')
