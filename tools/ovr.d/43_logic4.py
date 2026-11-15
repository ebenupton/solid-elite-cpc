# Main loop part 2 (round 3, label prefix nz).
#
# ---- M% after the roll/pitch: the speed and flight keys, DELT4, the laser (M:3027 to MA3). One unit, so no
# far jump at noescp. The 6502 carry is kept in the Z80 carry throughout (the callees may read it): zero tests
# are INC/DEC, CMP results get a CCF, AND with memory runs only when the key byte is non-zero and keeps the
# carry, and the laser's AND #&FA is two RES. X (C) and Y (E) change only where the 6502 loads them.
refs['M'].add(0x2F1F)
def _nzand(a,skip,far=False):
    # A (non-zero) AND (a), carry kept; Z from the result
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
O('M',0x3027,0x3110,f'''LD A,(LM_2F1F)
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
@C LB4_9B2C
@C LM_2977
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
@C LB4_8BCE
nzma25:
LD A,(207)
INC A
DEC A
JR Z,nzma24
LD A,(91)
INC A
DEC A
@J M LM_30C6
@C LM_7944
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
@C LM_361D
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
@J Z LM_30AE
{_nzand('0x0C62','LM_30AE',True)}
LD A,(0x0873)
INC A
DEC A
@J NZ LM_30AE
@J  LM_3F8D
LM_30AE:
LD A,(202)
INC A
DEC A
JR Z,nzw1
@C LB4_A482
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
@C LB4_8B6E
nzma64:
LM_30C6:
LD A,(204)
INC A
DEC A
JR Z,nzma68
{_nzand('0x0C60','nzma68')}
LD (0x0871),A
nzma68:
LD A,(117)
SRL A
LD L,0
RR L
SRL A
RR L
LD H,A
LD (118),HL
XOR A
LD (90),A
LD A,(0x0878)
INC A
DEC A
JR NZ,nzma3
LD A,(200)
INC A
DEC A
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
@C LM_29C7
@C LB4_9538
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
