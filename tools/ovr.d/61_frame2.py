# Frame layer (B6) native rewrites, round 2.  Label prefix gz.
_gz_items={(i.map,i.addr) for i in items}
def _gzO(mp,a,b,t=''):
    assert (mp,a) in _gz_items and (mp,b) in _gz_items, ('gz override bounds',mp,hex(a),hex(b))
    O(mp,a,b,t)
for _a in (0x8000,0x8019,0x8062,0x8064,0x8095,0x80BA,0x80BF,0x81B4,0x8842,0x88D2,0x88D3,0x9855,0xB416,0xB64B):
    refs['B6'].add(_a)
for _a in (0x2291,0x2294,0x2295): refs['M'].add(_a)

# ---- f_lists (B6 &8744-&8769): empty the frame's lists; exits Y = f_ysav, A = HI(F_SR)
_gzO('B6',0x8744,0x8769,'''XOR A
LD (LM_2291),A
LD (LB6_9855),A
LD (LB6_8019),A
LD (LB6_8064),A
LD (LB6_8095),A
LD (LB6_80BA),A
LD (LM_2294),A
LD HL,LB6_B64B
LD (LB6_8062),HL
LD A,(LB6_81B4)
LD E,A
INC E
DEC E
LD A,HIGH LB6_B64B
RET''')

# ---- f_bufpatch (B6 &8814-&8842): only f_wcov (compiled) still reads patched operands; f_discdirty and the
# text overlay are native and look at F_BACK themselves.
_gzO('B6',0x8814,0x8842,'''LD A,(LB6_8000)
LD C,A
LD HL,LB6_8842
ADD HL,BC
LD A,(HL)
LD (OB6_93CD+1),A
INC HL
INC HL
LD A,(HL)
LD (OB6_93C2+1),A
RET''')

# ---- f_discs (B6 &884A-&88D2) and f_discdirty (B6 &88D4-&88F2)
_gzO('B6',0x884A,0x88D2,'''LD A,(LM_2294)
OR A
JR Z,gzds_ns
LD A,(LB6_80BA)
OR A
LD HL,0x0001
JR Z,gzds4
LD A,(LM_2295)
LD HL,LB6_80BF
CP (HL)
LD HL,0x0201
JR NC,gzds4
LD HL,0x0102
JR gzds4
gzds_ns:
LD A,(LB6_80BA)
OR A
LD HL,0
JR Z,gzds4
LD L,2
gzds4:
LD (LB6_88D2),HL
LD A,(LB6_8000)
LD C,A
LD A,L
LD HL,LB6_B416
ADD HL,BC
CP (HL)
JR Z,gzds5
LD (HL),A
CALL gz_dd
gzds5:
LD A,(LB6_88D2)
OR A
JR Z,gzds9
DEC A
JR Z,gzds6
LD A,5
LD (0x0E),A
LD A,0x5A
LD (0x0F),A
@C LB6_8938
@C LB6_947B
OR A
@C LM_22EF
RET
gzds6:
LD A,0xFF
LD (0x0E),A
LD A,0xFA
LD (0x0F),A
@C LB6_88F2
@C LB6_9477
OR A
@C LM_22EF
RET
gzds9:
LD A,1
LD (0x1133),A
XOR A
LD (0x1134),A
@C LM_22EF
RET''')
_gzO('B6',0x88D4,0x88F2,'''gz_dd:
LD A,(LB6_8000)
LD HL,LB6_8842
ADD A,L
LD L,A
ADC A,H
SUB L
LD H,A
LD D,(HL)
INC HL
INC HL
LD C,(HL)
INC HL
INC HL
LD A,(HL)
INC HL
INC HL
LD B,(HL)
PUSH BC
LD H,A
LD L,0x35
LD E,0xF5
LD B,192
gzdd1:
LD A,(HL)
EX DE,HL
CP (HL)
JR NC,gzdd2
LD (HL),A
gzdd2:
EX DE,HL
INC HL
INC DE
DJNZ gzdd1
POP BC
LD H,B
LD L,0x75
LD D,C
LD E,0xB5
LD B,192
gzdd3:
LD A,(HL)
EX DE,HL
CP (HL)
JR C,gzdd4
LD (HL),A
gzdd4:
EX DE,HL
INC HL
INC DE
DJNZ gzdd3
LD D,B
LD E,0xFF
SCF
RET''')
