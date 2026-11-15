# Native Z80 for more of the planet engine (map B7): PF_HOOK with pf_hold, pfo_t, pf_note and pfn_xy (gfx-planet7.asm).
# Labels here are prefixed qz (exec'd after 30_planet.py, whose O ranges inside are dropped).
for _a in (0xB1CE,0xB21A,0xB21B,0xB21C,0xB21E,0xB220,0xB22F,0xB23B,0xB786,0xB788,0xB78A,0xB78B,0xB78C,0xB78D,0xB78E,0xB78F,
           0xB790,0xB792,0xB794,0xB795,0xB796,0xB798): refs['B7'].add(_a)
refs['M'].add(0x229A)
OV.pop(('B7',0xB4A6),None); OV.pop(('B7',0xB4FA),None)
_q=lambda a:f'LB7_{a:04X}'
def _clamp(n):
    return f'''LD A,H
OR A
JP M,qzc0{n}
JR NZ,qzc1{n}
LD A,L
CP 193
JR C,qzc2{n}
qzc1{n}:
LD A,192
JR qzc2{n}
qzc0{n}:
XOR A
qzc2{n}:
'''
O('B7',0xB484,0xB61B,f'''PUSH AF
PUSH BC
PUSH DE
XOR A
LD ({_q(0xB21A)}),A
LD A,(0x85)
SRL A
AND 1
LD (LM_229A),A
LD A,(0x57)
OR A
JP NZ,qzh9
LD A,(0x56)
CP 6
JP C,qzh9
LD ({_q(0xB220)}),A
LD ({_q(0xB78A)}),A
LD HL,0x10
LD DE,{_q(0xB1CE)}
LD BC,23
'''+'LDI\n'*23+f'''LD D,B
LD HL,(0x14)
LD ({_q(0xB21C)}),HL
LD ({_q(0xB786)}),HL
LD HL,(0x22)
LD ({_q(0xB21E)}),HL
LD ({_q(0xB788)}),HL
XOR A
LD ({_q(0xB21B)}),A
CALL qzhold
JR C,qzh3h
LD A,(LM_229A)
OR A
JR NZ,qzh2
INC A
LD ({_q(0xB21B)}),A
CALL LB7_B61B
JR qzh3
qzh2:
CALL LB7_B635
qzh3:
LD A,0x80
LD ({_q(0xB78B)}),A
LD A,({_q(0xB78A)})
LD ({_q(0xB78C)}),A
LD A,(0x85)
LD ({_q(0xB78D)}),A
LD A,(0x0877)
LD ({_q(0xB78E)}),A
LD A,(0x84)
LD ({_q(0xB78F)}),A
LD A,({_q(0xB21A)})
LD ({_q(0xB794)}),A
LD A,({_q(0xB21B)})
LD ({_q(0xB795)}),A
LD HL,({_q(0xB21C)})
LD ({_q(0xB790)}),HL
LD HL,({_q(0xB21E)})
LD ({_q(0xB792)}),HL
qzh3h:
LD A,({_q(0xB21A)})
LD HL,{_q(0xB21B)}
OR (HL)
JR Z,qzh7
LD HL,LM_229A
SET 7,(HL)
qzh7:
LD HL,{_q(0xB1CE)}
LD DE,0x10
LD BC,23
'''+'LDI\n'*23+f'''qzh9:
POP DE
POP BC
POP AF
RET
qzhold:
LD A,({_q(0xB78B)})
OR A
RET P
LD A,(0xA4)
AND 0x7F
CP 2
LD A,1
JR C,qzo1
LD A,3
qzo1:
LD HL,0x84
AND (HL)
RET Z
LD A,({_q(0xB78A)})
LD HL,{_q(0xB78C)}
CP (HL)
JP NZ,qzo0
LD A,(0x85)
INC HL
CP (HL)
JP NZ,qzo0
LD A,(0x0877)
INC HL
CP (HL)
JP NZ,qzo0
LD A,(0x84)
INC A
INC HL
CP (HL)
JP NZ,qzo0
DEC A
LD (HL),A
LD HL,({_q(0xB21C)})
LD DE,({_q(0xB790)})
OR A
SBC HL,DE
LD ({_q(0xB796)}),HL
LD HL,({_q(0xB21E)})
LD DE,({_q(0xB792)})
OR A
SBC HL,DE
LD ({_q(0xB798)}),HL
LD HL,({_q(0xB21C)})
LD ({_q(0xB790)}),HL
LD HL,({_q(0xB21E)})
LD ({_q(0xB792)}),HL
LD A,({_q(0xB794)})
OR A
JR Z,qzo3
LD B,A
LD IX,{_q(0xB23B)}
LD IY,{_q(0xB22F)}
qzo2:
LD L,(IX+15)
LD H,(IX+16)
LD DE,({_q(0xB796)})
ADD HL,DE
LD (IX+15),L
LD (IX+16),H
LD L,(IX+17)
LD H,(IX+18)
LD DE,({_q(0xB798)})
ADD HL,DE
LD (IX+17),L
LD (IX+18),H
LD L,(IY+0)
LD H,(IY+1)
ADD HL,DE
LD (IY+0),L
LD (IY+1),H
{_clamp('a')}LD (IX+20),A
LD L,(IY+2)
LD H,(IY+3)
ADD HL,DE
LD (IY+2),L
LD (IY+3),H
{_clamp('b')}LD (IX+21),A
LD DE,24
ADD IX,DE
LD DE,4
ADD IY,DE
DJNZ qzo2
qzo3:
LD A,({_q(0xB794)})
LD ({_q(0xB21A)}),A
LD A,({_q(0xB795)})
LD ({_q(0xB21B)}),A
LD D,0
SCF
RET
qzo0:
OR A
RET''')

# ---- B7c DTL1 (DETOK's search for token X): scan for the X-th terminator, then V and Y as the 6502 leaves them
O('B7c',0x8138,0x8148,'''PUSH AF
LD HL,(0x3A)
ADD HL,DE
qzd1:
LD A,(HL)
CP 0x57
JR Z,qzd3
qzd2:
INC HL
JR qzd1
qzd3:
DEC C
JR NZ,qzd2
LD DE,(0x3A)
OR A
SBC HL,DE
LD E,L
LD A,(0x3B)
ADD A,H
LD (0x3B),A
LD D,0
POP AF
JR C,qzd4
XOR A
JR qzd5
qzd4:
XOR A
SCF
qzd5:''')
