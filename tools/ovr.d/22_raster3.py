# Native Z80 disc renderer, third generation (label prefix sz).  Exec'd after 21_raster2.py, whose helpers and
# rzslot list it uses.  The two-colour row loop (r_dmb's rows without a dirty extent) is rewritten around a
# strip writer with the row's screen base patched in once per changed row (szw), and the one-colour rows handled
# inline; the rarer row kinds still go to 21's rzp / rzq.
import re as _re

# ---- szw: pixels C..E (C <= E) of the current row in colour D.  Row base: szw_lo / szw_hi (set per row).
# Clobbers A, B, C, E, H, L; keeps D, IX, IY and the shadow set.
_SZW_RUN='LD (HL),D\nINC L\n'*62
_SZW=f'''szw:
LD A,C
RRCA
RRCA
AND 63
szw_lo:
OR 0
LD L,A
szw_hi:
LD H,0
LD A,E
XOR C
CP 4
JR NC,szw_m
LD B,{_LM}
LD A,(BC)
LD C,E
INC B
LD E,A
LD A,(BC)
AND E
LD E,A
LD A,D
XOR (HL)
AND E
XOR (HL)
LD (HL),A
RET
szw_m:
LD B,{_LM}
LD A,(BC)
LD B,A
LD A,D
XOR (HL)
AND B
XOR (HL)
LD (HL),A
INC L
LD A,C
AND 0xFC
LD B,A
LD A,E
AND 0xFC
SUB B
CP 8
JP C,szw_l
RRCA
CPL
ADD A,127
LD (szw_j+1),A
szw_j:
JR $
{_SZW_RUN}szw_l:
LD B,{_RM}
LD C,E
LD A,(BC)
LD B,A
LD A,D
XOR (HL)
AND B
XOR (HL)
LD (HL),A
RET
'''
# row C's screen base into szw (clobbers A, H, L)
_SZBASE='''LD H,HIGH zrl
LD L,C
LD A,(HL)
LD (szw_lo+1),A
INC H
LD A,(HL)
LD (szw_hi+1),A
'''
# A = the one-colour row C's colour (NDN bit 7: colour B; row parity: even / odd).  Clobbers B.
_szcn=[0]
def _szcol():
    _szcn[0]+=1; p=f'szc{_szcn[0]}'
    return f'''LD B,0x0E
LD A,(BC)
RLA
JR C,{p}b
BIT 0,C
LD A,(14)
JR Z,{p}x
LD A,(15)
JR {p}x
{p}b:
BIT 0,C
LD A,(0x17F6)
JR Z,{p}x
LD A,(0x17F7)
{p}x:
'''

# ---- the loop over rows without a dirty extent: C = row, B = 0, IX = R_DISCR(buf) + &60 + row.
rzslot('szx1+1','HIGH(LB5_9000)','HIGH(LB5_9300)')
_SZM=f'''szm_lp:
LD B,0x0E
LD A,(BC)
LD L,C
szx1:
LD H,HIGH(LB5_9000)
CP (HL)
JP NZ,szm_ch
ADD A,A
JP NZ,szm_nz
LD B,0x0F
LD A,(BC)
LD D,A
CP (IX+0x60)
JR NZ,sz1_c
LD A,C
ADD A,0x35
LD L,A
LD H,0x11
LD A,(HL)
CP (IX-0x60)
JP Z,szm_nx
LD E,A
JR sz1_d
sz1_c:
LD A,C
ADD A,0x35
LD L,A
LD H,0x11
LD E,(HL)
sz1_d:
LD A,D
sz_cl:
CP 0
JR NC,sz1_e
sz_cl2:
LD D,0
sz1_e:
sz_cr:
LD A,0
CP E
JR NC,sz1_f
LD E,A
sz1_f:
LD IYL,C
{_SZBASE}LD H,(IX-0x60)
LD L,(IX+0x60)
LD A,E
CP D
JP C,sz1_emp
LD (IX-0x60),E
LD (IX+0x60),D
LD A,H
CP L
JP C,sz1_on
CP D
JP C,sz1_ap
LD A,E
CP L
JP C,sz1_ap
; overlapping: D = nl, E = nr, H = or, L = ol, C = row
LD A,E
CP H
JR Z,sz1_r0
JR NC,sz1_w1
LD A,H
sz1_w1:
OR 3
LD B,0x1D
LD (BC),A
LD A,D
CP L
JR Z,sz1_l0
JR C,sz1_w2
LD A,L
sz1_w2:
AND 0xFC
LD B,0x10
LD (BC),A
PUSH HL
PUSH DE
CALL sz1_left
POP DE
POP HL
LD C,IYL
JR sz1_right
; no left strip (right only): WL = (min(nr, or) + 1) AND &FC
sz1_l0:
LD A,E
CP H
JR C,sz1_w3
LD A,H
sz1_w3:
INC A
AND 0xFC
LD B,0x10
LD (BC),A
JR sz1_right
; no right strip: left only, WL = min(nl, ol) AND &FC, WR = (max(nl, ol) - 1) OR 3
sz1_r0:
LD A,D
CP L
JR Z,szm_rl
JR NC,sz1_w4
LD A,L
sz1_w4:
DEC A
OR 3
LD B,0x1D
LD (BC),A
LD A,D
CP L
JR C,sz1_w5
LD A,L
sz1_w5:
AND 0xFC
LD B,0x10
LD (BC),A
CALL sz1_left
JR szm_rl
; right strip: nr > or: or+1 .. nr in the colour; nr < or: nr+1 .. or black
sz1_right:
LD A,E
CP H
JR C,sz1_rs
{_szcol()}LD D,A
LD C,H
INC C
CALL szw
JR szm_rl
sz1_rs:
INC A
LD C,A
LD E,H
LD D,0
CALL szw
szm_rl:
LD C,IYL
LD B,0
szm_nx:
INC C
INC IX
szm_e:
LD A,0
CP C
JP NZ,szm_lp
RET
; old span black, then the new one: WL = min, WR = max
sz1_ap:
LD A,D
CP L
JR C,sz1_a1
LD A,L
sz1_a1:
AND 0xFC
LD B,0x10
LD (BC),A
LD A,E
CP H
JR NC,sz1_a2
LD A,H
sz1_a2:
OR 3
LD B,0x1D
LD (BC),A
PUSH DE
LD C,L
LD E,H
LD D,0
CALL szw
POP DE
LD C,IYL
JR sz1_nw
; old empty: the new span
sz1_on:
LD A,D
AND 0xFC
LD B,0x10
LD (BC),A
LD A,E
OR 3
LD B,0x1D
LD (BC),A
sz1_nw:
{_szcol()}LD C,D
LD D,A
CALL szw
JR szm_rl
; new empty: sl, sr = 255, 0; the old span black (if any)
sz1_emp:
LD (IX+0x60),255
LD (IX-0x60),0
LD A,H
CP L
JR C,szm_rl
LD A,L
AND 0xFC
LD B,0x10
LD (BC),A
LD A,H
OR 3
LD B,0x1D
LD (BC),A
LD C,L
LD E,H
LD D,0
CALL szw
JR szm_rl
; left strip (D = nl <> L = ol; C = row): nl < ol: nl .. ol-1 in the colour; nl > ol: ol .. nl-1 black
sz1_left:
LD A,D
CP L
JR NC,sz1_ls
LD A,L
DEC A
LD E,A
{_szcol()}LD C,D
LD D,A
JP szw
sz1_ls:
DEC A
LD E,A
LD C,L
LD D,0
JP szw
; count 1..3, the same count and colour (A = 2 count)
szm_nz:
LD D,A
LD B,0x0F
LD A,(BC)
CP (IX+0x60)
JR NZ,szm_ch
LD A,C
ADD A,0x35
LD L,A
LD H,0x11
LD A,(HL)
CP (IX-0x60)
JR NZ,szm_ch
LD B,0
{_ndx(0)}{_bdx(0,'CP (HL)')}JR NZ,szm_chb
LD A,D
CP 4
JP C,szm_nx
{_ndx(1)}{_bdx(1,'CP (HL)')}JR NZ,szm_chb
LD A,D
CP 6
JP C,szm_nx
{_ndx(2)}{_bdx(2,'CP (HL)')}JP Z,szm_nx
szm_chb:
LD B,0
CALL rzq
JP szm_rl
szm_ch:
LD B,0
CALL rzp
JP szm_rl
'''
# splice it into 21's r_dmb (keeping its set-up, dirty split and dirty-row loop)
_i0=_RZM.index('rzm0_lp:'); _i1=_RZM.index('rzm1_lp:')
_SZMT=(_RZM[:_i0]+_SZM+_RZM[_i1:]).replace('CALL rzm0_lp','CALL szm_lp').replace('(rzm0_e+1)','(szm_e+1)')
_SZMT=_SZMT.replace('LD A,(10)\nLD (rz2_cl+1),A\n','LD A,(10)\nLD (rz2_cl+1),A\nLD (sz_cl+1),A\nLD (sz_cl2+1),A\n')
_SZMT=_SZMT.replace('LD A,(11)\nLD (rz2_cr+1),A\n','LD A,(11)\nLD (rz2_cr+1),A\nLD (sz_cr+1),A\n')
assert 'sz_cl2+1' in _SZMT and 'sz_cr+1' in _SZMT
O('B5d',0x822F,0x83FE,'; zrl via zspan\n'+_SZMT+_SZW+_dum(*_RZOLD))

# ---- R_SETBUF again: drop the slots whose code was replaced above, then re-emit (keep last)
_szdef=set()
for (_m,_a),(_b,_t) in OV.items():
    for _l in _re.findall(r'^\s*([A-Za-z_][A-Za-z0-9_]*):',_t,_re.M): _szdef.add(_l)
rzbuf[:]=[e for e in rzbuf if e[0].split('+')[0] in _szdef]
O('B5',0x9662,0x976A,_rzsetbuf())
