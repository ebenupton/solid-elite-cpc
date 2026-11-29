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
LD HL,LB7_B1CE+20
INC (HL)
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
LD HL,(0x14)
LD ({_q(0xB21C)}),HL
LD ({_q(0xB786)}),HL
LD HL,(0x22)
LD ({_q(0xB21E)}),HL
LD ({_q(0xB788)}),HL
XOR A
LD ({_q(0xB21B)}),A
CALL qzhold
JP C,qzh3h
LD HL,0x10
LD DE,{_q(0xB1CE)}
LD BC,23
'''+'LDI\n'*23+f'''LD D,B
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
LD HL,{_q(0xB1CE)}
LD DE,0x10
LD BC,23
'''+'LDI\n'*23+f'''qzh3h:
LD A,({_q(0xB21A)})
LD HL,{_q(0xB21B)}
OR (HL)
JR Z,qzh9
LD HL,LM_229A
SET 7,(HL)
qzh9:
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
LD ({_q(0xB790)}),HL
OR A
SBC HL,DE
LD ({_q(0xB796)}),HL
LD HL,({_q(0xB21E)})
LD DE,({_q(0xB792)})
LD ({_q(0xB792)}),HL
OR A
SBC HL,DE
LD ({_q(0xB798)}),HL
LD A,H
OR L
JR NZ,qzv1
LD BC,({_q(0xB796)})
LD A,B
OR C
JR NZ,qzv1
LD A,(LB7_B1CE+20)
DEC A
LD (LB7_B1CE+20),A
qzv1:
LD A,({_q(0xB794)})
OR A
JR Z,qzo3
LD B,A
EX DE,HL
LD IY,({_q(0xB796)})
LD HL,{_q(0xB22F)}
EXX
LD BC,({_q(0xB798)})
LD DE,18
LD HL,{_q(0xB23B)}+15
EXX
qzo2:
EXX
LD A,(HL)
ADD A,IYL
LD (HL),A
INC HL
LD A,(HL)
ADC A,IYH
LD (HL),A
INC HL
LD A,(HL)
ADD A,C
LD (HL),A
INC HL
LD A,(HL)
ADC A,B
LD (HL),A
INC HL
INC HL
EXX
LD A,(HL)
ADD A,E
LD (HL),A
LD C,A
INC HL
LD A,(HL)
ADC A,D
LD (HL),A
INC HL
JR NZ,qzk1a
LD A,C
CP 193
JR C,qzc2a
qzc1a:
LD A,192
qzc2a:
EXX
LD (HL),A
INC HL
EXX
LD A,(HL)
ADD A,E
LD (HL),A
LD C,A
INC HL
LD A,(HL)
ADC A,D
LD (HL),A
INC HL
JR NZ,qzk1b
LD A,C
CP 193
JR C,qzc2b
qzc1b:
LD A,192
qzc2b:
EXX
LD (HL),A
ADD HL,DE
EXX
DJNZ qzo2
qzo3:
LD A,({_q(0xB794)})
LD ({_q(0xB21A)}),A
LD A,({_q(0xB795)})
LD ({_q(0xB21B)}),A
LD D,0
SCF
RET
qzk1a:
JP P,qzc1a
XOR A
JR qzc2a
qzk1b:
JP P,qzc1b
XOR A
JR qzc2b
qzo0:
OR A
RET''')

# ---- B7c DTL1 (DETOK's search for token X): scan for the X-th terminator, then V and Y as the 6502 leaves them
O('B7c',0x8138,0x8148,'''PUSH AF
PUSH BC
LD HL,(0x3A)
ADD HL,DE
LD D,C
LD BC,0
LD A,0x57
qzd1:
CPIR
DEC D
JR NZ,qzd1
POP BC
LD C,D
LD DE,(0x3A)
SCF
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

# ---- pf_tilt and pft_add: pcv from INWK vectors (registers: IXL f, IXH x, IYH y, IYL k2; r in DE)
for _a in (0xB221,0xB222,0xB223,0xB224,0xB225,0xB226,0xB229,0xB22A,0xB71E): refs['B7'].add(_a)
def _tilt():
    t=f'''LD IXL,A
LD IXH,C
LD IYH,E
LD L,0
LD A,E
OR A
JR Z,qzt0
INC L
LD A,IXL
AND 12
JR Z,qzt0
INC L
CP 4
JR Z,qzt0
INC L
qzt0:
LD H,0
LD BC,{_q(0xB71E)}
ADD HL,BC
LD A,(HL)
LD ({_q(0xB229)}),A
LD BC,4
ADD HL,BC
LD A,(HL)
LD ({_q(0xB22A)}),A
ADD HL,BC
LD A,(HL)
LD IYL,A
LD A,IYH
OR A
JP NZ,qzt2
'''
    for i in (4,2,0):
        t+=f'''LD A,IXH
ADD A,{0x9C+i}
LD L,A
LD H,0
LD C,(HL)
INC L
LD A,(HL)
LD B,A
AND 0x7F
SRL A
RR C
LD L,A
LD A,B
AND 0x80
OR L
LD ({_q(0xB221+i+1)}),A
LD A,C
LD ({_q(0xB221+i)}),A
'''
    t+='LD B,0\nLD D,B\nRET\nqzt2:\n'
    for i in (4,2,0):
        t+=f'''LD A,IXH
ADD A,{0x9C+i}
LD L,A
LD H,0
LD C,(HL)
INC L
LD A,(HL)
LD B,A
AND 0x7F
SRL A
RR C
LD H,A
LD L,C
LD A,IXL
RRCA
XOR B
RLA
JR C,qzu{i}
EX DE,HL
JR qzv{i}
qzu{i}:
EX DE,HL
LD HL,0
OR A
SBC HL,DE
EX DE,HL
qzv{i}:
LD A,IYH
ADD A,{0x9C+i}
LD L,A
LD H,0
LD C,(HL)
INC L
LD A,(HL)
LD B,A
AND 0x7F
LD H,A
LD L,C
LD A,IYL
qzw{i}:
SRL H
RR L
DEC A
JR NZ,qzw{i}
LD A,IXL
RRCA
RRCA
XOR B
RLA
JR C,qzx{i}
ADD HL,DE
JR qzy{i}
qzx{i}:
EX DE,HL
OR A
SBC HL,DE
qzy{i}:
LD A,H
OR A
JP P,qzz{i}
XOR A
SUB L
LD L,A
SBC A,A
SUB H
OR 0x80
LD H,A
qzz{i}:
LD ({_q(0xB221+i)}),HL
'''
    t+='LD B,0\nLD D,B\nRET'
    return t
O('B7',0xB685,0xB71E,_tilt())
O('B7',0xB72A,0xB786)

# ---- pm_isqrt: A = X = floor(sqrt(pm_tt)), pm_tt = the remainder, Y = 0 (pis_sq inline as a QS lookup)
refs['B7'].add(0xACE1)
O('B7',0xAC73,0xACE1,f'''LD HL,(0x20)
LD A,H
OR L
JR NZ,qzi0
LD C,A
LD E,A
RET
qzi0:
LD A,H
OR A
JR Z,qzs
qzi1:
CP 64
JR NC,qzi3
qzi2:
ADD HL,HL
ADD HL,HL
INC B
LD A,H
CP 64
JR C,qzi2
qzi3:
ASSERT (HIGH(LM_7000)&1)==0
ADD A,LOW({_q(0xACE1)}-64)
LD E,A
ADC A,HIGH({_q(0xACE1)}-64)
SUB E
LD D,A
LD A,(DE)
CP 255
JR Z,qzi4
INC A
LD C,A
EX DE,HL
LD L,A
LD H,HIGH(LM_7000)/2
ADD HL,HL
LD A,E
SUB (HL)
INC H
INC H
LD A,D
SBC A,(HL)
LD A,C
JR NC,qzi4
DEC A
qzi4:
INC B
DEC B
JR Z,qzi6
qzi5:
SRL A
DJNZ qzi5
qzi6:
LD C,A
LD L,A
LD H,HIGH(LM_7000)/2
ADD HL,HL
LD E,(HL)
INC H
INC H
LD D,(HL)
LD HL,(0x20)
SBC HL,DE
LD (0x20),HL
LD A,C
LD E,0
LD D,E
RET
qzs:
LD A,L
CP 64
JR NC,qzs3
qzs2:
ADD A,A
ADD A,A
INC B
CP 64
JR C,qzs2
ADD A,LOW({_q(0xACE1)}-64)
LD E,A
ADC A,HIGH({_q(0xACE1)}-64)
SUB E
LD D,A
LD A,(DE)
RRCA
RRCA
RRCA
RRCA
AND 15
qzs5:
SRL A
DJNZ qzs5
JR qzs6
qzs3:
ADD A,LOW({_q(0xACE1)}-64)
LD E,A
ADC A,HIGH({_q(0xACE1)}-64)
SUB E
LD D,A
LD A,(DE)
RRCA
RRCA
RRCA
RRCA
AND 15
qzs6:
LD C,A
LD A,L
LD L,C
LD H,HIGH(LM_7000)/2
ADD HL,HL
SUB (HL)
LD (0x20),A
LD A,C
LD E,0
LD D,E
RET''')
