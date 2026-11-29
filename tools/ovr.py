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
# stl_pat: operands of the two multiply templates (mlb at X=0, mla at X=&EE)
def _o(mp,a): return lab(mp,a+1)
_mlb=[0x3B32,0x3B36,0x3B39,0x3B3E,0x3B41]; _mla=[a+0xEE for a in _mlb]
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
O('M',0x38F0,0x393D,"AND 31\nINC C\nDEC C\nJP NZ,zstlA\n"+_pat(_mlb)+"\nzstlA:\n"+_pat(_mla))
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
