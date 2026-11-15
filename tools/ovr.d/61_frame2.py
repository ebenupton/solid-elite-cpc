# Frame layer (B6) native rewrites, round 2.  Label prefix gz.
_gz_items={(i.map,i.addr) for i in items}
def _gzO(mp,a,b,t=''):
    assert (mp,a) in _gz_items and (mp,b) in _gz_items, ('gz override bounds',mp,hex(a),hex(b))
    O(mp,a,b,t)
for _a in (0x801A,0x80BB,0x80BD,0x80C0,0x847B,0x847C,0xA5CD,0xA5EF,0xB28E,0x8000,0x8019,0x8062,0x8064,0x8095,0x80BA,0x80BF,0x81B4,0x8842,0x88D2,0x88D3,0x9855,0xB416,0xB64B):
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
LD (gzwc_dl+2),A
INC HL
INC HL
LD A,(HL)
LD (gzwc_dr+2),A
LD A,(LM_229C)
OR A
RET P
XOR A
LD (gzdc_v),A
RET''')

# ---- f_wcov (B6 &93AE-&93D4): A = top, X = x, Y = row -> carry: covered (R_WR/R_WL, or this buffer's dirty span)
_gzO('B6',0x93AE,0x93D4,'''LD (0xE0),A
LD B,A
LD A,C
LD (0xE1),A
LD H,0x1D
LD L,E
LD A,(HL)
OR A
JR Z,gzwc2
CP B
JR C,gzwc2
LD H,0x10
LD A,C
CP (HL)
JR NC,gzwc9
gzwc2:
gzwc_dr:
LD HL,0x12B5
ADD HL,DE
LD A,(HL)
OR A
JR Z,gzwc8
CP B
JR C,gzwc8
gzwc_dl:
LD HL,0x11F5
ADD HL,DE
LD A,C
CP (HL)
JR NC,gzwc9
gzwc8:
LD B,0
OR A
RET
gzwc9:
LD B,0
SCF
RET''')

# ---- f_flt (B6 &B190-&B1C8): the sun's flare (T_FLARE with this buffer's dirty tables), then f_text2
_gzO('B6',0xB190,0xB1C8,'''LD A,(LM_2294)
OR A
JR Z,gzft9
LD A,(0x0877)
LD HL,0x1DE0
OR (HL)
LD L,0xE2
OR (HL)
JR NZ,gzft9
LD A,(0x1DDF)
OR A
JR Z,gzft9
XOR 0x80
LD (0x10),A
LD A,(0x1DE1)
CP 0xC0
JR NC,gzft9
SUB 0x60
LD (0x11),A
LD A,(gzwc_dl+2)
LD C,A
LD A,(gzwc_dr+2)
LD E,A
LD A,(LB6_88D3)
SRL A
RRA
LD (0x1DE3),A
@C LM_231D
gzft9:
@J  LB6_921D''')

# ---- F_PLANET (B6 &8442-&849C, F_PLZH/L data kept): record the planet (TYPE even) or the sun
_gzO('B6',0x8442,0x847B,'''LD A,(0x85)
RRA
JP C,LB6_847D
LD HL,(0x14)
LD (LB6_80BB),HL
LD HL,(0x22)
LD (LB6_80BD),HL
LD A,(0x56)
LD (LB6_80BF),A
LD A,(0x85)
LD (LB6_80C0),A
LD A,(0xA4)
OR A
JR Z,$+4
LD A,0xFF
LD HL,0xA3
OR (HL)
LD (LB6_847B),A
LD A,(0xA2)
LD (LB6_847C),A
LD A,0xFF
LD (LB6_80BA),A
OR A
RET''')
_gzO('B6',0x847D,0x849C,'''LD HL,(0x14)
LD (0x1DDF),HL
LD HL,(0x22)
LD (0x1DE1),HL
LD A,(0x56)
LD (LM_2295),A
LD A,0xFF
LD (LM_2294),A
OR A
SCF
RET''')

# ---- f_sdot (B6 &8D2D-&8DB7): ship X as a dot: x = 128 +- 256 F_RP0/Z, y = 96 -+ 256 F_RP3/Z (fsd_div: HL / DE)
_gzO('B6',0x8D2D,0x8DB7,'''LD IX,LB6_B28E
ADD IX,BC
LD E,(IX+72)
LD D,(IX+84)
LD (0x20),DE
LD L,(IX+0)
LD H,(IX+12)
CALL gzsd_div
BIT 7,(IX+24)
JR NZ,gzsq1
XOR 0x80
JP P,gzsq9
JR gzsq2
gzsq1:
CPL
ADD A,0x81
JR NC,gzsq9
gzsq2:
LD (0x25),A
LD L,(IX+36)
LD H,(IX+48)
CALL gzsd_div
BIT 7,(IX+60)
JR NZ,gzsq3
CPL
ADD A,0x61
JR NC,gzsq9
JR gzsq4
gzsq3:
ADD A,0x60
JR C,gzsq9
CP 0xBE
JR NC,gzsq9
gzsq4:
LD (0x24),A
LD D,0
LD HL,LB6_801A
ADD HL,BC
LD E,(HL)
LD HL,LB6_A5CD
ADD HL,DE
LD A,(HL)
LD (6),A
LD HL,LB6_A5EF
ADD HL,DE
LD A,(HL)
LD (7),A
LD A,(0x25)
LD C,A
LD A,(0x24)
LD E,A
LD A,3
@C LM_23A6
RET
gzsq9:
LB6_8D6B:
LD D,0
RET
; HL / DE -> A = 8-bit quotient (the 6502's restoring loop with a sentinel bit), (0x22) = remainder low, (0x24) = A
gzsd_div:
LD A,1
gzsd1:
ADD HL,HL
JR C,gzsd3
SBC HL,DE
JR NC,gzsd2
ADD HL,DE
OR A
RLA
JR NC,gzsd1
JR gzsd4
gzsd3:
OR A
SBC HL,DE
gzsd2:
SCF
RLA
JR NC,gzsd1
gzsd4:
LD (0x24),A
LD B,A
LD A,L
LD (0x22),A
LD A,B
LD B,0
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

# ---- f_disc2 (B6 &8BB7-&8C37): the second disc, then empty the rows the last frame's second disc had
# (R_S2T..R_S2B of this buffer) outside the new one; T_DISCROWS with carry set.  Emptying rows ends the
# planet rows' keep (gzdc_v).
_gzO('B6',0x8BB7,0x8C37,'''LD A,(LB6_88D3)
OR A
JR Z,gzd29
DEC A
JR Z,gzd21
LD A,5
LD (6),A
LD A,0x5A
LD (7),A
@C LB6_8938
JR gzd22
gzd21:
LD A,0xFF
LD (6),A
LD A,0xFA
LD (7),A
@C LB6_88F2
gzd22:
XOR A
LD (gzdc_v),A
LD A,(LB6_8000)
LD C,A
LD HL,0x1117
ADD HL,BC
LD A,(HL)
LD HL,0x1134
CP (HL)
JR NC,$+3
LD A,(HL)
LD (0xE0),A
LD D,A
LD HL,0x1115
ADD HL,BC
LD E,(HL)
LD A,(0x1133)
CP E
JR NC,$+3
LD E,A
gzd24:
LD A,E
LD HL,0x1133
CP (HL)
JR NC,gzd26
LD A,D
CP E
JR C,gzd27
LD H,0x0F
LD L,E
LD (HL),0xFF
LD A,E
ADD A,0x35
LD L,A
LD H,0x11
LD (HL),0
INC E
JR NZ,gzd24
gzd26:
LD A,(0x1134)
LD E,A
gzd2a:
LD A,E
CP D
JR NC,gzd27
INC E
LD H,0x0F
LD L,E
LD (HL),0xFF
LD A,E
ADD A,0x35
LD L,A
LD H,0x11
LD (HL),0
JR gzd2a
gzd27:
LD D,0
SCF
@C LM_22EF
RET
gzd29:
LD A,(LB6_8000)
LD C,A
LD HL,0x1115
ADD HL,BC
LD A,(HL)
INC A
RET Z
LD A,0xFF
LD (0x1133),A
XOR A
LD (0x1134),A
JR gzd22''')
# f_enter uses F_HW as scratch: the planet rows' keep ends
_gzO('B6',0x8769,0x876B,'XOR A\nLD (gzdc_v),A\nLD A,64')

# R_POLY writes its edge tables over R_NDISCL/R_NDISCR: the planet rows' keep ends at every polygon
_gzpi='XOR A\nLD (gzdc_v),A\n'
_gzO('B6',0x9003,0x9006,_gzpi+'@C LM_2378')
_gzO('B6',0xAAB8,0xAABB,_gzpi+'@C LM_2378')
_gzO('B6',0xAAEE,0xAAF1,_gzpi+'@J  LM_2378')
_gzO('B6',0xB288,0xB28B,'LD (0x0FC8),A\n'+_gzpi)

# ---- f_sight1 (B6 &937A-&93AE): the sight is gone (GSIGHT clear) and was drawn in this buffer: mark its box dirty
for _a in (0x9378,): refs['B6'].add(_a)
refs['M'].add(0x2290)
_gzO('B6',0x937A,0x93AE,'''LD A,(LB6_8000)
LD C,A
LD HL,LB6_9378
ADD HL,BC
LD A,(HL)
OR A
RET Z
LD A,(LM_2290)
OR A
RET NZ
LD (HL),A
LD A,0x6C
LD (8),A
LD A,0x94
LD (9),A
LD E,0x60
CALL gz_mdy
LD A,0x80
LD (8),A
LD (9),A
LD E,0x4C
gzsg1:
LD A,E
LD (0xDE),A
CALL gz_mdy
LD A,(0xDE)
INC A
LD E,A
CP 0x75
JR C,gzsg1
RET''')

# ---- ff_stars9 (B6 &861E-&8626): f_gback when f_gz is set
refs['B6'].add(0x971E)
_gzO('B6',0x861E,0x8626,'''LD A,(LB6_971E)
OR A
JP P,gzfs9
@C LB6_978C
gzfs9:''')

# ---- ff_lin (B6 &85F5-&85F8): f_lines inline in F_FRAME (the bomb's 9 lines in FC_PLINE, the enemy lasers in
# FC_ELASER) through T_LINE with 8-bit ends; and T_KCOMMIT (&85FB) only in K mode
for _a in (0x9855,0x80C1,0xB402,0xB40C,0x8064,0x8065,0x8071,0x807D,0x8089): refs['B6'].add(_a)
def _gzline(x1,y1):
    return f'''LD HL,{x1}
ADD HL,BC
LD A,(HL)
LD (0x0FC4),A
LD HL,{y1}
ADD HL,BC
LD A,(HL)
LD (0x0FC6),A
LD E,A
LD A,(0x0FC4)
LD C,A
XOR A
LD (0x0FC1),A
LD (0x0FC3),A
LD (0x0FC5),A
LD (0x0FC7),A
@C LM_238B
'''
_gzO('B6',0x85F5,0x85F8,f'''LD HL,(OB6_85F5)
LD A,L
CP LOW(F_LB6_8C64)
JR NZ,gzfl_o
LD A,H
CP HIGH(F_LB6_8C64)
JR Z,gzfl_i
gzfl_o:
CALL zjphl
JP gzfl9
OB6_85F5:
DW F_LB6_8C64
gzfl_i:
LD A,(LB6_9855)
OR A
JP P,gzfl3
LD A,(LB6_80C1+3)
LD (6),A
LD (7),A
XOR A
LD (0xDE),A
gzfl2:
LD A,(0xDE)
LD C,A
LD HL,LB6_B402
ADD HL,BC
LD A,(HL)
LD (0xE0),A
LD (0x0FC0),A
LD HL,LB6_B40C
ADD HL,BC
LD A,(HL)
LD (0xE1),A
LD (0x0FC2),A
{_gzline('LB6_B402+1','LB6_B40C+1')}LD A,(0xDE)
INC A
LD (0xDE),A
CP 9
JR C,gzfl2
gzfl3:
LD A,(LB6_8064)
OR A
JR Z,gzfl9
LD A,(LB6_80C1+2)
LD (6),A
LD (7),A
XOR A
LD (0xDE),A
gzfl1:
LD A,(0xDE)
LD C,A
LD HL,LB6_8065
ADD HL,BC
LD A,(HL)
LD (0xE0),A
LD (0x0FC0),A
LD HL,LB6_8071
ADD HL,BC
LD A,(HL)
LD (0xE1),A
LD (0x0FC2),A
{_gzline('LB6_807D','LB6_8089')}LD A,(0xDE)
INC A
LD (0xDE),A
LD HL,LB6_8064
CP (HL)
JR C,gzfl1
gzfl9:''')
_gzO('B6',0x85FB,0x85FE,'''LD A,(LM_229C)
OR A
JP P,gzkc9
@C LM_253A
gzkc9:''')
