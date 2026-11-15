# overrides of 6502 ranges by Z80 text
def O(mp,a,b,t=''): OV[(mp,a)]=(b,t)
O('M',0x2987,0x299D,'LD C,255\nLD A,8')        # SOUS1 (sound chip write)
refs['M'].add(0x2B0A)
O('M',0x2ACA,0x2B09)                            # IRQ1
O('M',0x2F7C,0x2F9E)                            # T1SYNC
O('B4',0xB6B1,0xB728,'RET')                     # FILLKL (harness injects at RDKEY+5)
O('B4',0xB72A,0xB73B,'LD C,A')                  # DKS5 scan
O('B7c',0x8000,0x8028)                          # SETINTS

# the store runs: code that is replaced by zrun
_r0=[a for m,a,_ in P.labels['r_run0']][0]
for r in range(24):
    for x in range(_r0+r*256,_r0+r*256+191):
        t=at['B5'].get(x)
        if t is not None: SKIPIT.add(t.idx)
print('run items skipped',len(SKIPIT),hex(_r0))
refs['M'].add(0x229C)
O('B5d',0x8D52,0x8D5E,'''LD HL,LB5d_8D63
LD A,(LM_229C)
OR A
JP P,zfnb0
LD HL,LB5d_8DB3
zfnb0:
LD (OB5d_8DAB),HL''')
# stl_pat: operands of the two multiply templates (mlb at X=0, mla at X=&EE)
def _o(mp,a): return lab(mp,a+1)
_mlb=[0x39AF,0x39B3,0x39B6,0x39BB,0x39BE]; _mla=[a+0xEE for a in _mlb]
def _pat(L):
    o=[_o('M',a) for a in L]
    return f"""LD ({o[0]}),A
LD ({o[1]}),A
LD ({o[3]}),A
XOR 255
ADD A,1
LD ({o[2]}),A
LD ({o[4]}),A
LD A,HIGH(LM_7000)-1
ADC A,0
LD ({lab('M',L[2]+2)}),A
ADC A,2
LD ({lab('M',L[4]+2)}),A
RET"""
refs['M'].add(0x7000)
O('M',0x38E3,0x3906,"AND 31\nINC C\nDEC C\nJP NZ,zstlA\n"+_pat(_mlb)+"\nzstlA:\n"+_pat(_mla))
# pcr11: the two rows of ADC # operands
_t=""
for i,(k,a) in enumerate(zip([0xAFA4,0xAFAA,0xAFB0,0xAFB6],[0xAFC9,0xAFCF,0xAFD5,0xAFDB])):
    refs['B7'].add(0xB1FF+i); refs['B7'].add(0xB1FB+i)
    _t+=f"LD A,(LB7_{0xB1FF+i:04X})\nLD ({_o('B7',k)}),A\nLD A,(LB7_{0xB1FB+i:04X})\nLD ({_o('B7',a)}),A\n"
O('B7',0xAE8B,0xAEA5,_t+"LD C,24\nLD E,4")
# ---- native span writer r_sw (pixels X..Y of the row, colour A), CPC layout
_cross=[a for m,a,_ in P.labels['cross'] if m=='B5d' and 0x8400<a<0x8434][0]
refs['B5'].add(0x9E00); refs['B5'].add(0x9F00)
_RSW=f'''JP zsw_a
LB5d_8434:
LD (22),A
LB5d_8436:
zsw_a:
LD A,(23)
LD L,A
LD H,HIGH zrl
LD D,(HL)
INC H
LD H,(HL)
LD A,C
RRCA
RRCA
AND 63
ADD A,D
LD L,A
LD A,(22)
LD D,A
LD B,HIGH(LB5_9E00)
LD A,E
XOR C
CP 4
JR C,zsw_one
LD A,(BC)
LD B,A
LD A,D
XOR (HL)
AND B
XOR (HL)
LD (HL),A
INC L
LD A,E
RRCA
RRCA
AND 63
LD B,A
LD A,C
RRCA
RRCA
AND 63
INC A
SUB B
JR Z,zsw_r
NEG
LD B,A
zsw_l:
LD (HL),D
INC L
DJNZ zsw_l
zsw_r:
LD B,HIGH(LB5_9F00)
LD C,E
LD A,(BC)
LD B,A
LD A,D
XOR (HL)
AND B
XOR (HL)
LD (HL),A
LD B,0
LD D,0
SCF
RET
zsw_one:
LD A,(BC)
LD B,HIGH(LB5_9F00)
LD C,E
LD E,A
LD A,(BC)
AND E
LD B,A
LD A,D
XOR (HL)
AND B
XOR (HL)
LD (HL),A
LD B,0
LD D,0
OR A
RET'''
O('B5d',_cross,0x84E6,_RSW)
