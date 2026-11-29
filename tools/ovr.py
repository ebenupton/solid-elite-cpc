# overrides of 6502 ranges by Z80 text
import json as _json
# rebase: overrides whose 6502 range changed upstream are switched off here until rewritten (rebase_text.py writes
# the list; delete an entry once its override matches the new source)
_OFF={(m,a) for m,a,*_ in _json.load(open(ROOT+'tools/rebase_off.json'))}
def _okr(mp,a,b):
    if a not in at[mp] or b<=a: return False
    if b in at[mp]: return True
    k=max(k for k in at[mp] if k<b); return at[mp][k].addr+len(at[mp][k].bytes)==b
def O(mp,a,b,t=''):
    if (mp,a) in _OFF: return
    if not _okr(mp,a,b):
        print('REBASE-OFF bad range',mp,hex(a),hex(b),sys._getframe(1).f_code.co_filename.split('/')[-1],sys._getframe(1).f_lineno); return
    OV[(mp,a)]=(b,t)
O('M',0x297C,0x2992,'LD C,255\nLD A,8')        # SOUS1 (sound chip write)
refs['M'].add(0x2B0A)
O('M',0x2ABF,0x2B09)                            # IRQ1
O('M',0x2F7C,0x2F9E)                            # T1SYNC
O('B4',0xBAD5,0xBB4C,'RET')                     # FILLKL (harness injects at RDKEY+5)
O('B4',0xBB4E,0xBB5F,'LD C,A')                  # DKS5 scan
O('B7c',0x8000,0x8028)                          # SETINTS

# the store runs: code that is replaced by zrun
_r0=[a for m,a,_ in P.labels['r_run0']][0]
for r in range(24):
    for x in range(_r0+r*256,_r0+r*256+191):
        t=at['B5'].get(x)
        if t is not None: SKIPIT.add(t.idx)
print('run items skipped',len(SKIPIT),hex(_r0))
refs['M'].add(0x22CB)
O('B5d',0x8D3B,0x8D51,'''LD HL,LB5d_8D58
LD A,(LM_22CB)
OR A
JP P,zfnb0
LD HL,LB5d_8DB0
zfnb0:
LD (OB5d_8DA7),HL''')
# stl_pat (upstream 1d4fe0c, d1049b4): A AND 31 -> the multiplier of template X (0 MLSA, &7A MLS2A, &E8 MLSB),
# unless unchanged; a zero multiplier turns the template's first instruction into BRA mlsk (an opcode patch, which
# x6z cannot compile): here a flag that the template's native head (below) tests.  Exit: A = Y, N/Z from it, C = 0.
def _o(mp,a): return lab(mp,a+1)
refs['M'].add(0x7000)
_STLT=[(0x3A43,0x3A7C),(0x3ABD,0x3AF6),(0x3B2B,0x3B9A)]
def _pat(b,k):
    o1,o2,o3,o4,o5=(_o('M',b+d) for d in (7,0xB,0xE,0x13,0x16))
    return f"""zstp{k}:
LD A,({o1})
CP L
JR NZ,zstp{k}a
SCF
RET
zstp{k}a:
LD A,L
LD ({o1}),A
LD ({o2}),A
LD ({o4}),A
NEG
LD ({o3}),A
LD ({o5}),A
LD A,L
CP 1
LD A,HIGH(LM_7000)-1
ADC A,0
LD ({lab('M',b+0xE+2)}),A
ADC A,2
LD ({lab('M',b+0x16+2)}),A
LD A,L
OR A
LD A,0
JR NZ,$+3
INC A
LD (zstlf{k}),A
LD A,E
OR A
RET
zstlf{k}:
DB 0
"""
O('M',0x38F0,0x392C,"AND 31\nLD L,A\nLD A,C\nCP 0x7A\nJR Z,zstp1\nJR NC,zstp2\n"+''.join(_pat(b,k) for k,(b,_) in enumerate(_STLT)))
for _k,(_b,_sk) in enumerate(_STLT):
    O('M',_b,_b+2,f"LD HL,zstlf{_k}\nBIT 0,(HL)\nJP NZ,LM_{_sk:04X}\nLD (0x7C),A")
# pcr11: the two rows of ADC # operands
_t=""
for i,(k,a) in enumerate(zip([0xB3A4,0xB3AB,0xAFB0,0xB3B9],[0xB363,0xB36A,0xB371,0xB378])):
    refs['B7'].add(0xB1FF+i); refs['B7'].add(0xB581+i)
    _t+=f"LD A,(LB7_{0xB1FF+i:04X})\nLD ({_o('B7',k)}),A\nLD A,(LB7_{0xB581+i:04X})\nLD ({_o('B7',a)}),A\n"
O('B7',0xAE8B,0xAEA5,_t+"LD C,24\nLD E,4")
# ---- native span writer r_sw (pixels X..Y of the row, colour A), CPC layout
_cross=[a for m,a,_ in P.labels['cross'] if m=='B5d' and 0x8400<a<0x8491][0]
refs['B5'].add(0x9E00); refs['B5'].add(0x9F00)
_RSW=f'''JP zsw_a
LB5d_8491:
LD (22),A
LB5d_8493:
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
# (_RSW: superseded by the r_sw override in 21_raster2)
# STARS1's patch of stlk's BNE into BRA when DELTA = 255 (an opcode patch x6z cannot compile): DELTA <= 40 always
# in flight (the cache is used): dropped (X is reloaded after it, the flags by the next LDA)
O('M',0x394F,0x395A,'')
