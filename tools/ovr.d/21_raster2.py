# Native Z80 disc renderer, second generation (label prefix rz).  Exec'd after 20_raster.py: its O()s
# replace some of 20's ranges.  Conventions inside: C = row, IX = R_DISCR(buf) + &60 + row
# ((IX-&60) = sr, (IX+&60) = sl), IYL = row, IYH = the disc colour byte.
# Per-buffer constants are SMC slots set by R_SETBUF (rzbuf list below).

_RZSR=(0x13D5,0x16D5)          # R_DISCR0/1 + &60
_RZSL=(0x14,0x17)              # page of R_DISCL0/1 (low byte &35 + row: no page crossing)
rzbuf=[]                       # (slot label, value buf 0, value buf 1): LD (slot),A
def rzslot(name,v0,v1):
    rzbuf.append((name,v0,v1)); return name


# rzs: the span core for native callers (as zspan_y, without the B = D = 0 exit)
import re as _re
_RZS=_SPAN.replace('LD B,0\nLD D,B\nRET','RET')
for _a,_b in (('zspan_1','rzs_1'),('zspan_y','rzs'),('zspan_j','rzs_j'),('zspan:','rzs_a:')): _RZS=_RZS.replace(_a,_b)
# fold the SUB 2 of the jump offset into a 2-byte never-executed pad after the JR (same landing address)
assert _RZS.count('SUB 2\nLD (rzs_j+1),A\n')==1 and _RZS.count('rzs_j:\nJR $\n')==1
_RZS=_RZS.replace('SUB 2\nLD (rzs_j+1),A\n','LD (rzs_j+1),A\n').replace('rzs_j:\nJR $\n','rzs_j:\nJR $\nDW 0\n')

# ---- r_dp2: one-colour disc row.  Only the difference of old and new spans is written.
# rz2: C = row, IX set, IYH = colour; (23) = row.  Returns C = row, B = D = 0.
# (r_dp2's own entry, B5d &88B2/&88B4: row in X, IX and the colour set up from it, has no caller in the port: the
# native callers enter at rz2)
_RZ2=f'''rz2:
LD IYL,C
rz2_cl:
LD D,0
LD B,0x0F
LD A,(BC)
CP D
JR C,rz2_a
LD D,A
rz2_a:
LD L,C
LD H,HIGH({_NDR})
rz2_cr:
LD A,0
CP (HL)
JR C,rz2_b
LD A,(HL)
rz2_b:
LD E,A
LD H,(IX-0x60)
LD L,(IX+0x60)
CP D
JP C,rz2_emp
LD (IX-0x60),E
LD (IX+0x60),D
LD A,H
CP L
JP C,rz2_on
CP D
JP C,rz2_ap
LD A,E
CP L
JP C,rz2_ap
; overlapping: H = oR, L = oL, D = nL, E = nR, C = row
LD B,0x1D
LD A,E
CP H
JR Z,rz2_q
JR NC,rz2_m1
LD A,H
rz2_m1:
OR 3
LD (BC),A
LD A,D
CP L
JR Z,rz2_wr
JR C,rz2_m2
LD A,L
rz2_m2:
AND 0xFC
JR rz2_wl
rz2_wr:
LD A,E
CP H
JR C,rz2_m3
LD A,H
rz2_m3:
INC A
AND 0xFC
JR rz2_wl
rz2_q:
LD A,D
CP L
JR Z,rz2_x
JR NC,rz2_m4
LD A,L
rz2_m4:
DEC A
OR 3
LD (BC),A
LD A,D
CP L
JR C,rz2_m5
LD A,L
rz2_m5:
AND 0xFC
rz2_wl:
LD B,0x10
LD (BC),A
LD A,(LB5_99D6)
CP C
JR C,rz2_t
LD A,C
LD (LB5_99D6),A
rz2_t:
LD A,C
LD (LB5_99D7),A
PUSH HL
PUSH DE
LD A,D
CP L
JR Z,rz2_r
JR C,rz2_lg
LD C,L
DEC A
LD E,A
LD D,0
JR rz2_lp
rz2_lg:
LD C,D
LD A,L
DEC A
LD E,A
LD D,IYH
rz2_lp:
LD A,IYL
LD L,A
CALL rzs
rz2_r:
POP DE
POP HL
LD A,E
CP H
JR Z,rz2_x
JR C,rz2_rs
LD C,H
INC C
LD D,IYH
JR rz2_rp
rz2_rs:
LD C,E
INC C
LD E,H
LD D,0
rz2_rp:
LD A,IYL
LD L,A
CALL rzs
rz2_x:
LD A,IYL
LD C,A
LD B,0
LD D,B
RET
; apart: old black, then new; WL = min, WR = max
rz2_ap:
LD A,D
CP L
JR C,rz2_a1
LD A,L
rz2_a1:
AND 0xFC
LD B,0x10
LD (BC),A
LD A,E
CP H
JR NC,rz2_a2
LD A,H
rz2_a2:
OR 3
LD B,0x1D
LD (BC),A
CALL rz2_pw
PUSH DE
LD C,L
LD E,H
LD D,0
LD A,IYL
LD L,A
CALL rzs
POP DE
rz2_nw:
LD C,D
LD D,IYH
LD A,IYL
LD L,A
CALL rzs
JR rz2_x
; old empty: the new span
rz2_on:
LD A,D
AND 0xFC
LD B,0x10
LD (BC),A
LD A,E
OR 3
LD B,0x1D
LD (BC),A
CALL rz2_pw
JR rz2_nw
; new empty: sl, sr = 255, 0; the old span black (if any)
rz2_emp:
LD (IX+0x60),255
LD (IX-0x60),0
LD A,H
CP L
JR C,rz2_x
LD A,L
AND 0xFC
LD B,0x10
LD (BC),A
LD A,H
OR 3
LD B,0x1D
LD (BC),A
CALL rz2_pw
LD C,L
LD E,H
LD D,0
LD A,IYL
LD L,A
CALL rzs
JR rz2_x
rz2_pw:
LD A,(LB5_99D6)
CP C
JR C,rz2_p1
LD A,C
LD (LB5_99D6),A
rz2_p1:
LD A,C
LD (LB5_99D7),A
RET
'''
O('B5d',0x88B2,0x8A02,'; zrl via zspan\n'+_RZ2+_RZS+_dum('OB5d_88C3','OB5d_88C8'))

# ---- two-colour discs: r_dmb (the row loop), r_dq (boundaries moved), r_dpe (strips), r_dpst.
# Edge lists (raster_strips.asm): rzO/rzN[0] = left end, [1..3] boundaries, [4] = end after the right end;
# k = max(counts) after the virtual boundary; edges 0..k then the right end (index k+1) through rzR{k}.
# wmin/wmax of the strips in D'/E' (rzput).
# The old boundaries per buffer (r_bdx0..2, BBC &9240/&90C0/&9180, buffer 1 at +&300) are relaid out inside the same
# six pages: r_bdx0 and r_bdx1 page-aligned at +&100 / +&200 (buffer 1 +&400 / +&500), r_bdx2 in the 64-byte tails
# after the 192-row tables: row r at page (+&000 or +&300) + (r >> 6), low byte &C0 + (r AND 63).  r_bdn stays.
# Only native code reads or writes them (_bdx, r_bstore in 22).
_BDX=[('LB5_9000+0x100','LB5_9000+0x400'),('LB5_9000+0x200','LB5_9000+0x500'),None]
_NDX=_NDXT[:3]
for _a in (0x9240,0x9540,0x90C0,0x93C0,0x9180,0x9480,0x9000,0x9300,0x99C3,0x99DF,0x99BB,0x99D7,0xAAC4,0xAAD2,0xB5C0,0x9639,0x9600,0xABC7,0xABC8,0xADB6,0xADB7): refs['B5'].add(_a)
_rzn=[0]
def _nm():
    _rzn[0]+=1; return f'rzx{_rzn[0]}'
def _bdx(i,op='LD A,(HL)'):
    # HL = r_bdx<i>[row] (B = 0, C = row), then op
    # (keeps A and the flags; B need not be 0)
    n=_nm()
    if i<2:
        rzslot(n+'+1',f'HIGH({_BDX[i][0]})',f'HIGH({_BDX[i][1]})')
        return f'{n}:\nLD H,HIGH({_BDX[i][0]})\nLD L,C\n{op}\n'
    rzslot(n+'+1','HIGH(LB5_9000)','HIGH(LB5_9300)')
    return f'PUSH AF\nLD A,C\nRLCA\nRLCA\nAND 3\n{n}:\nADD A,HIGH(LB5_9000)\nLD H,A\nLD A,C\nOR 0xC0\nLD L,A\nPOP AF\n{op}\n'
def _bdn():
    n=_nm(); rzslot(n+'+1','HIGH(LB5_9000)','HIGH(LB5_9300)')
    return f'{n}:\nLD H,HIGH(LB5_9000)\n'
def _dl(tgt,n=None):
    # dirty? (R_DIRTYL[row] <> 255) -> tgt with A = dL + 1 (B = 0)
    if n is None:
        n=_nm(); rzslot(n+'+1','0x11','0x14')
    return f'LD B,0\n{"LD D,B\n" if tgt=="LB5_AAD2" else ""}DB 0x21\n{n}:\nDW 0x11F5\nADD HL,BC\nLD A,(HL)\nINC A\nJP NZ,{tgt}\n'
def _ndx(i): return f'LD H,{_NDX[i]>>8}\nLD L,C\nLD A,(HL)\n'

def _loop(d):
    p=f'rzm{d}'
    sm=_dl('LB5_AAD2','OB5d_8287') if d else ''
    gd=_dl('LB5d_82C2') if d else ''
    return f'''{p}_lp:
LD B,0x0F
LD A,(BC)
CP (IX+0x60)
JR NZ,{p}_ch
LD L,C
LD H,HIGH({_NDR})
LD A,(HL)
CP (IX-0x60)
JR NZ,{p}_ch
LD B,0x0E
LD A,(BC)
LD L,C
{_bdn()}CP (HL)
JR NZ,{p}_ch
ADD A,A
JR NZ,{p}_nz
{p}_sm:
{sm}{p}_nx:
INC C
INC IX
{p}_e:
LD A,0
CP C
JP NZ,{p}_lp
RET
{p}_nz:
LD D,A
LD B,0
{_ndx(0)}{_bdx(0,'CP (HL)')}JR NZ,{p}_chb
LD A,D
CP 4
JR C,{p}_sm
{_ndx(1)}{_bdx(1,'CP (HL)')}JR NZ,{p}_chb
LD A,D
CP 6
JR C,{p}_sm
{_ndx(2)}{_bdx(2,'CP (HL)')}JR Z,{p}_sm
{p}_chb:
{gd}LD B,0
CALL rzq
JP {p}_rl
{p}_ch:
{_dl('LB5d_82C2') if d else ''}LD B,0
CALL rzp
{p}_rl:
LD C,IYL
LD B,0
JP {p}_nx
{p}_rl2:
LD A,(23)
LD C,A
LD B,0
JP {p}_nx
'''
rzslot('rzm_ixh+1',_RZSR[0]>>8,_RZSR[1]>>8)
_RZM=f'''LD (rzm_en+1),A
LD A,(10)
LD (rz2_cl+1),A
LD A,(11)
LD (rz2_cr+1),A
LD A,C
LD (rzm_st+1),A
ADD A,{_RZSR[0]&255}
LD IXL,A
rzm_ixh:
LD A,{_RZSR[0]>>8}
ADC A,0
LD IXH,A
; zddf (rt.asm): set by f_discdirty (61_frame2's gz_dd), which folds the old disc into DIRTY on rows outside
; R_PRDYT..R_PRDYB: then every row is looked at as the 6502's r_dmb does (rzm1), not only R_PRDYA..R_PRDYZ.
; A bit per buffer (bit b = buffer b), cleared only by this buffer's r_dmb: plain frames (r_dla/r_dlb) leave the
; stale extents where they are, so they can outlive frames of either buffer
LD A,(LB5_99C9)
INC A
LD HL,zddf
AND (HL)
JR Z,rzm_nd
XOR (HL)
LD (HL),A
LD D,0
LD A,191
JR rzm_nd2
rzm_nd:
LD A,(LB5_99DE)
LD D,A
LD A,(LB5_99DF)
rzm_nd2:
CP D
JR C,rzm_all
INC A
LD E,A
LD A,D
CP C
JR NC,rzm_d1
LD A,C
rzm_d1:
LD D,A
LD A,(rzm_en+1)
CP E
JR C,rzm_d2
LD A,E
rzm_d2:
LD E,A
LD A,D
CP E
JR NC,rzm_all
CP C
JR Z,rzm_s2
LD (rzm0_e+1),A
PUSH DE
CALL rzm0_lp
POP DE
rzm_s2:
LD A,E
LD (rzm1_e+1),A
PUSH DE
CALL rzm1_lp
POP DE
LD A,(rzm_en+1)
CP E
JR Z,rzm_fin
JR rzm_a2
rzm_all:
LD A,(rzm_en+1)
rzm_a2:
LD (rzm0_e+1),A
CALL rzm0_lp
rzm_fin:
rzm_en:
LD A,0
DEC A
LD HL,LB5_99D7
CP (HL)
JR C,rzm_f1
LD (HL),A
rzm_f1:
rzm_st:
LD A,0
LD C,A
LD HL,LB5_99D6
CP (HL)
JR NC,rzm_f2
LD (HL),A
rzm_f2:
LD B,0
LD D,B
RET
{_loop(0)}{_loop(1)}LB5d_82C2:
LD D,0
LD E,C
LD H,0x0F
LD L,C
LD A,(HL)
AND (IX+0x60)
INC A
JR NZ,rzm_gg
LB5d_82CD:
LD E,C
XOR A
LD (LB5_AAC4),A
CALL LB5_B5C0
JP rzm1_rl2
rzm_gg:
CALL LB5d_8A02
JP rzm1_nx
'''

# rzput: pixels C..E in colour D, noted in D' (min C), E' (last E)
_RZPUT='''rzput:
LD A,C
EXX
CP D
JR NC,rzput1
LD D,A
rzput1:
EXX
LD A,E
EXX
LD E,A
EXX
LD A,IYL
LD L,A
JP rzs
'''
# rze0: the left end; rze1: boundaries j = 1..min(k,3) then the right end (index j+1, rzeR), as rze<j>/rzR<j> were,
# one loop (0 in the gate: written for size): IX = rzN+j (rzO = rzN-5), the strip colours by parity of j by swapping
# rzc0/rzc1 after each step (rzcol sets both before every rze0/rze1 call); IX kept for the callers
_RZE=f'''rze0:
LD A,(rzN)
LD HL,rzO
CP (HL)
JR Z,rze1
JR C,rze0_l
DEC A
LD E,A
LD C,(HL)
LD D,0
CALL rzput
JR rze1
rze0_l:
LD C,A
LD A,(HL)
LD HL,rzN+1
CP (HL)
JR C,rze0_b
LD A,(HL)
rze0_b:
CP C
JR Z,rze1
DEC A
LD E,A
LD A,(rzc0)
LD D,A
CALL rzput
rze1:
PUSH IX
LD IX,rzN+1
CALL rzeL
POP IX
RET
rzeL:
LD A,(IX+0)
CP (IX-5)
JR Z,rzeL_n
JR C,rzeL_l
CALL rzeG
JR rzeL_n
rzeL_l:
LD C,A
LD A,(IX-5)
CP (IX+1)
JR C,$+5
LD A,(IX+1)
CP C
JR Z,rzeL_n
DEC A
LD E,A
LD A,(rzc1)
LD D,A
CALL rzput
rzeL_n:
LD HL,(rzc0)
LD A,L
LD L,H
LD H,A
LD (rzc0),HL
INC IX
LD A,IXL
CP LOW(rzN+4)
JR Z,rzeR
DEC IYH
JR NZ,rzeL
rzeR:
LD A,(IX+0)
CP (IX-5)
RET Z
JR NC,rzeG
LD C,A
LD A,(IX-5)
DEC A
LD E,A
LD D,0
JP rzput
; A = rzN[j] > rzO[j]: pixels max(rzO[j], rzN[j-1]) .. rzN[j]-1 in (rzc0), if any
rzeG:
LD E,A
LD C,(IX-5)
LD A,(IX-1)
CP C
JR C,$+3
LD C,A
LD A,C
CP E
RET NC
DEC E
LD A,(rzc0)
LD D,A
JP rzput
'''
# boundary loads: A = count (1..3), C = row, B = 0
def _ldb(lst,src):
    p=f'rzl{lst}{_nm()}'
    def one(i): return (_bdx(i) if src=='o' else _ndx(i))+f'LD (rz{lst}+{i+1}),A\n'
    return f'''CP 2
JR C,{p}1
JR Z,{p}2
{one(2)}{p}2:
{one(1)}{p}1:
{one(0)}'''
# combined: A = count (1..3): rzN[i+1] = NDX_i, rzO[i+1] = old bdx_i, bdx_i = NDX_i (i < count)
def _ldc():
    p=f'rzc{_nm()}'
    def one(i): return _ndx(i)+f'LD (rzN+{i+1}),A\nLD D,A\n'+_bdx(i).replace('PUSH AF\nLD A,C\n','LD A,C\n',1).replace('POP AF\nLD A,(HL)\n','LD A,(HL)\n',1)+f'LD (rzO+{i+1}),A\nLD (HL),D\n'
    return f'''CP 2
JR C,{p}1
JR Z,{p}2
{one(2)}{p}2:
{one(1)}{p}1:
{one(0)}'''
# pad: A = count (0..3): rz<lst>[count+1..3] = rz<lst>[4]
def _pad(lst):
    p=f'rzp{lst}'
    return f'''CP 3
JR Z,{p}3
DEC A
LD A,(rz{lst}+4)
JR Z,{p}1
JP P,{p}2
LD (rz{lst}+1),A
{p}1:
LD (rz{lst}+2),A
{p}2:
LD (rz{lst}+3),A
{p}3:
'''
# colours: A bit 7 = colour B at the left end -> rzc0, rzc1 (C = row)
_RZCOL='''rzcol:
RLA
BIT 0,C
JR NZ,rzcol1
JR C,rzcol3
LD A,(14)
LD L,A
LD A,(0x17F6)
LD H,A
LD (rzc0),HL
RET
rzcol3:
LD A,(0x17F6)
LD L,A
LD A,(14)
LD H,A
LD (rzc0),HL
RET
rzcol1:
JR C,rzcol4
LD A,(15)
LD L,A
LD A,(0x17F7)
LD H,A
LD (rzc0),HL
RET
rzcol4:
LD A,(0x17F7)
LD L,A
LD A,(15)
LD H,A
LD (rzc0),HL
RET
'''
# r_dq: C = row, D = 2 count (1..3), same span, count and colour, no dirty.  The ends do not move:
# rzN[0] = 0 and rzO/rzN[k+1] = 255 make the clamps vanish, as r_dq has none there.
_RZQ=f'''rzq:
LD A,C
LD (23),A
LD IYL,C
LD A,D
CP 2
JP NZ,rzq_g
LD L,C
LD HL,{_NDX[0]}
ADD HL,BC
LD E,(HL)
{_bdx(0)}LD (HL),E
LD D,A
LD B,0x0E
LD A,(BC)
LD B,0
LD H,A
LD L,C
LD A,D
CP E
JR C,rzq1r
LD C,E
DEC A
LD E,A
LD A,H
XOR 0x80
LD H,A
JR rzq1c
rzq1r:
LD C,D
DEC E
rzq1c:
BIT 0,L
JR NZ,rzq1o
BIT 7,H
LD A,(14)
JR Z,rzq1d
LD A,(0x17F6)
JR rzq1d
rzq1o:
BIT 7,H
LD A,(15)
JR Z,rzq1d
LD A,(0x17F7)
rzq1d:
LD D,A
LD A,E
OR A
JP Z,rzs
LD H,0x1D
LD (HL),E
LD H,0x10
LD (HL),C
JP rzs
rzq_g:
LD IYL,C
LD A,D
RRCA
LD IYH,A
LD E,A
CALL rzldc
XOR A
LD (rzN),A
DEC A
LD HL,rzO+1
LD D,0
ADD HL,DE
LD (HL),A
LD HL,rzN+1
ADD HL,DE
LD (HL),A
LD B,0x0E
LD A,(BC)
CALL rzcol
EXX
LD DE,0xFF00
EXX
CALL rze1
LD A,(23)
LD C,A
JP rzqst
'''
# r_dpe: C = row, B = 0, no dirty; span, count or colour changed
_RZP=f'''rzp:
LD A,C
LD (23),A
LD IYL,C
LD B,0x0E
LD A,(BC)
LD E,A
LD L,C
{_bdn()}LD D,(HL)
CP D
JP NZ,rzp_df
ADD A,A
JR NZ,rzp_sc
LD A,C
JR C,rzp_b
RRCA
LD A,(14)
JR NC,rzp_a1
LD A,(15)
rzp_a1:
LD IYH,A
LD B,0
JP rz2
rzp_b:
RRCA
LD A,(0x17F6)
JR NC,rzp_b1
LD A,(0x17F7)
rzp_b1:
LD IYH,A
LD B,0
JP rz2
rzp_sc:
RRCA
LD B,0
CP 1
JR NZ,rzp_sg
LD (rzok),A
LD (rznk),A
XOR A
LD (rzfm),A
LD A,E
JP rzf
rzp_sg:
LD IYH,A
PUSH DE
CALL rzldc
LD A,(IX+0x60)
LD (rzO),A
LD B,0x0F
LD A,(BC)
LD (rzN),A
LD B,0
LD A,IYH
LD E,A
LD D,B
LD HL,rzO+1
ADD HL,DE
LD A,(IX-0x60)
INC A
LD (HL),A
LD L,C
LD H,HIGH({_NDR})
LD A,(HL)
INC A
LD HL,rzN+1
ADD HL,DE
LD (HL),A
POP DE
LD A,E
CALL rzcol
EXX
LD DE,0xFF00
EXX
CALL rze0
JP rzpst
rzp_rq:
LD D,0
LD B,0
LD E,C
JP LB5d_8A02
rzp_nq:
CALL rz2
LD E,C
JP LB5_9639
rzp_df:
LD A,D
CP 0x40
JR Z,rzp_rq
INC B
LD A,(BC)
LD B,0
INC A
JR Z,rzp_nq
LD A,E
AND 7
CP 4
JR NC,rzp_rq
LD H,A
LD A,D
AND 3
LD L,A
LD (rzok),HL
LD A,(IX+0x60)
INC A
JP Z,rzp_oe
LD A,D
OR E
AND 2
JR NZ,rzp_gen
LD A,E
XOR D
RLA
JR NC,rzp_fs
LD A,(rzok)
LD HL,rznk
CP (HL)
JR C,rzp_fi
LD A,(HL)
OR A
JR NZ,rzp_gen
LD A,2
LD (rzfm),A
LD A,E
XOR 0x80
JP rzf
rzp_fi:
LD A,1
LD (rzfm),A
LD A,E
JP rzf
rzp_fs:
XOR A
LD (rzfm),A
LD A,E
JP rzf
rzp_gen:
PUSH DE
CALL rzld
POP DE
LD A,E
XOR D
RLA
LD A,E
JR NC,rzp_cs
LD A,(rznk)
LD L,A
LD A,(rzok)
CP L
JR C,rzp_il
LD A,L
CP 3
JP Z,rzp_rp
INC A
LD (rznk),A
LD HL,(rzN+1)
LD (rzN+2),HL
LD A,(rzN)
LD (rzN+1),A
LD A,E
XOR 0x80
JR rzp_cs
rzp_il:
INC A
LD (rzok),A
LD HL,(rzO+1)
LD (rzO+2),HL
LD A,(rzO)
LD (rzO+1),A
LD A,E
rzp_cs:
CALL rzcol
LD A,(rzok)
LD D,A
{_pad('O')}LD A,(rznk)
LD E,A
{_pad('N')}LD A,E
CP D
JR NC,rzp_k
LD A,D
rzp_k:
LD IYH,A
EXX
LD DE,0xFF00
EXX
CALL rze0
rzpst:
LD A,(23)
LD C,A
LD B,0x0F
LD A,(BC)
LD (IX+0x60),A
LD L,C
LD H,HIGH({_NDR})
LD A,(HL)
LD (IX-0x60),A
LD B,0x0E
LD A,(BC)
LD L,C
{_bdn()}LD (HL),A
rzqst:
LD B,0
EXX
LD A,E
LD L,D
EXX
OR A
RET Z
LD B,0x1D
LD (BC),A
EXX
LD A,L
EXX
LD B,0x10
LD (BC),A
LD B,0
RET
rzp_rp:
LD D,0
LD B,0
LD E,C
JP LB5d_8A02
rzp_oe:
LD D,0
LD E,C
CALL LB5_9600
CALL LB5_B4D2
LD H,0x0F
LD L,E
LD A,(HL)
LD (LB5_ABC8),A
LD H,HIGH({_NDR})
LD L,E
LD A,(HL)
LD (LB5_ABC9),A
LD A,255
LD (LB5_ABCC),A
XOR A
LD (LB5_ABCD),A
CALL LB5d_8784
LD A,(LB5_ABCC)
LD L,A
LD A,(LB5_ABCD)
EXX
LD E,A
EXX
LD A,L
EXX
LD D,A
EXX
LD A,(23)
LD C,A
LD B,0
LD A,(rznk)
OR A
JP Z,rzpst
CALL rzldc
JP rzpst
; rzld: the ends, and the boundaries per rzok/rznk (no padding); C = row, B = 0
rzld:
LD A,(IX+0x60)
LD (rzO),A
LD L,C
LD H,HIGH({_NDR})
LD A,(HL)
INC A
LD (rzN+4),A
LD H,0x0F
LD L,C
LD A,(HL)
LD H,A
LD L,(IX-0x60)
INC L
LD (rzO+4),HL
LD HL,(rzok)
LD A,L
CP H
JR NC,rzld1
LD A,H
rzld1:
OR A
RET Z
rzldc:
{_ldc()}RET
{_RZCOL}{_RZPUT}{_RZE}; rzf: strips with at most one boundary each side after the virtual one (k = 1), in registers:
; B = ol, C = nl, D = ob, E = nb, H = oe, L = ne.  A = colour byte (bit 7), C = row, B = 0 on entry.
rzf:
CALL rzcol
LD HL,{_NDX[0]}
ADD HL,BC
LD E,(HL)
{_bdx(0,'LD D,(HL)')}LD (HL),E
LD L,C
LD H,HIGH({_NDR})
LD A,(HL)
INC A
LD L,A
LD B,0x0F
LD A,(BC)
LD C,A
LD B,(IX+0x60)
LD A,(IX-0x60)
INC A
LD H,A
LD A,(rzok)
OR A
JR NZ,rzf_1
LD D,H
rzf_1:
LD A,(rznk)
OR A
JR NZ,rzf_2
LD E,L
rzf_2:
LD A,(rzfm)
DEC A
JR NZ,rzf_3
LD D,B
JR rzf_go
rzf_3:
DEC A
JR NZ,rzf_go
LD E,C
rzf_go:
EXX
LD DE,0xFF00
EXX
LD A,C
CP B
JR Z,rzf_e1
JR C,rzf_e0l
PUSH HL
PUSH DE
PUSH BC
LD E,C
DEC E
LD C,B
LD D,0
CALL rzput
POP BC
POP DE
POP HL
JR rzf_e1
rzf_e0l:
LD A,B
CP E
JR C,rzf_a
LD A,E
rzf_a:
CP C
JR Z,rzf_e1
PUSH HL
PUSH DE
PUSH BC
DEC A
LD E,A
LD A,(rzc0)
LD D,A
CALL rzput
POP BC
POP DE
POP HL
rzf_e1:
LD A,E
CP D
JR Z,rzf_r
JR C,rzf_e1l
LD A,D
CP C
JR NC,rzf_b
LD A,C
rzf_b:
CP E
JR NC,rzf_r
PUSH HL
PUSH DE
PUSH BC
LD C,A
DEC E
LD A,(rzc0)
LD D,A
CALL rzput
POP BC
POP DE
POP HL
JR rzf_r
rzf_e1l:
LD A,D
CP L
JR C,rzf_c
LD A,L
rzf_c:
CP E
JR Z,rzf_r
PUSH HL
PUSH DE
PUSH BC
DEC A
LD C,E
LD E,A
LD A,(rzc1)
LD D,A
CALL rzput
POP BC
POP DE
POP HL
rzf_r:
LD A,L
CP H
JP Z,rzpst
JR C,rzf_rl
LD A,H
CP E
JR NC,rzf_d
LD A,E
rzf_d:
CP L
JP NC,rzpst
LD C,A
LD E,L
DEC E
LD A,(rzc1)
LD D,A
CALL rzput
JP rzpst
rzf_rl:
LD C,L
LD E,H
DEC E
LD D,0
CALL rzput
JP rzpst
rzfm:
DB 0
rzok:
DB 0
rznk:
DB 0
rzc0:
DB 0
rzc1:
DB 0
rzO:
DS 5
rzN:
DS 5
 ASSERT rzN==rzO+5
'''
_RZOLD=['OB5d_8253','OB5d_825B','OB5d_8263','OB5d_8298','OB5d_82A4','OB5d_82B0','OB5d_82B5','OB5d_8321','OB5d_836A','OB5d_83BD',
        'OB5d_850C','OB5d_8529','OB5d_8543','OB5d_8558','OB5d_8759','OB5d_8761','OB5d_8767','OB5d_876D','OB5d_8597','OB5d_859C','OB5d_85A1']
O('B5d',0x8242,0x8411,'; zrl via zspan\n'+_RZM+_dum(*_RZOLD))
# r_sw (A = colour, X..Y on the row set up).  rs_put (8411: r_wmin/r_wmax, then r_sw) and cross have no caller
# in the port (the native rasteriser never calls them): dropped
O('B5d',0x8411,0x84EC,'''LB5d_8491:
LD (22),A
LB5d_8493:
LD A,(22)
LD D,A
LD A,(23)
LD L,A
CALL rzs
LD B,0
LD D,B
RET
''')
O('B5d',0x8507,0x8784,'; zrl via zspan\n'+_RZQ+_RZP)

# ---- R_STARPLOT: fast path native here (HL' = record pointer, the count from it); 20's zstrow for the rest.
# stqb (D = type 1..3, E = x, B = y; keeps C) plots one star and returns.  With R_SN = NOST+1 (the frame's only
# value: 21, ff_stars) the stars are unrolled (stqu<i>: absolute loads, colour in C, types 1/3, splits and clip
# mode through stqb's entries); any other count loops over stqb.
_i0=_STAR.index('LB5_B866:'); _i1=_STAR.index('zstrow:')
_NU=21
# the clip window (&0A-&0D) is patched into stqb/zstrow, and whether it holds the native stardust's stars (stw_wh,
# for stq_go), only when it changes (stw_w0/stw_w1 hold the last one; their initial 0s match the initial operands);
# the colour likewise (stw_cv).  stw_sub (the record base's low byte) and stw_kp (R_SK's address) per bank.
_RZSP=f'''LB5_B866:
LD HL,(10)
stw_w0:
LD DE,0
OR A
SBC HL,DE
JP NZ,stw_new
LD HL,(12)
stw_w1:
LD DE,0
SBC HL,DE
JP NZ,stw_new
stw_c:
LD A,({_SCOL})
stw_cv:
CP 0
JP NZ,stw_cnew
stw_b:
LD A,(LB5_99C9)
ADD A,LOW(LB5_99D2)
LD (stw_kp+1),A
SUB LOW(LB5_99D2)
EXX
LD HL,zsrec0
JR Z,rzsp_0
LD HL,zsrec1
rzsp_0:
LD A,L
LD (stw_sub+1),A
EXX
'''
# R_SN is only ever 0 (gfx-raster_init) or NOST+1 (ff_stars): 0 plots nothing (the generic loop over any other count is gone)
_RZSP+=f'''LD A,({_SN})
CP {_NU}
JP Z,stq_go
JP rzsp_x
'''
# per star (no-clip mode, R_SS = 2, not split): D = HIGH zsm2 throughout, the mask in B.  Every other case leaves
# through stqo<k> (R_SS <> 2, or every star in clip mode: stqcp<k>'s operand is then &FF, patched by stq_go) to
# stqoc_j, which plots through stqb (clip mode) or rzsp_t1x (no-clip: types 1, 3 and &83); a split star through
# stqx<k> (L = y, E = x).
# slot 0 is never a star (stars are 1..NOST: H_STAR/H_STAROFF and STARS1's record path index R_SS by the star
# number Y, and every star loop runs Y = NOSTM down to 1; F_INIT/f_direct0 clear R_SS, f_slot's box only clears
# and puts back): R_SS+0 is always 0, so the unroll starts at slot 1
# (size) the 20 slots as a loop of 4 over 5 copies (stqu0..4): IX = R_SS+k (R_SX = IX+21), IY = R_SY+k (R_SY is
# &130 above R_SS: out of IX's reach); +1 NOP a star (LD A,(IX+d)), +17 NOPs a pass, ~1.2K bytes less than 20 copies
assert _SX-_SS==21 and (_SS+_NU)>>8==_SS>>8 and _SY&255==0 and _NU==21
for _k in range(5):
    _RZSP+=f"""stqu{_k}:
LD A,(IX+{_k})
stqcp{_k}:
CP 0xFF
JP NZ,stqo{_k}
LD L,(IY+{_k})
LD H,HIGH zrl
LD E,(IX+{21+_k})
LD A,(DE)
OR A
JP Z,stqx{_k}
LD B,A
LD A,E
RRCA
RRCA
AND 63
OR (HL)
INC H
LD H,(HL)
LD L,A
LD A,(HL)
OR A
JR NZ,stqu{_k+1}
LD A,C
AND B
LD (HL),A
LD A,L
EXX
LD (HL),A
INC L
EXX
LD A,H
EXX
LD (HL),A
INC L
EXX
"""
_RZSP+=f"""stqu5:
LD A,IXL
ADD A,5
LD IXL,A
LD A,IYL
ADD A,5
LD IYL,A
CP {_NU}
JP C,stqu0
JP rzsp_x
"""
# clip mode: the flag at &1100 (40_logic: the native stardust's x and y bytes all in 2..252 / 1..191) clear, or a
# window that does not hold them (no-clip needs CL <= 2, CR >= 253, CT <= 1, CB >= 191): every star leaves through
# stqo<k> (stqcp<k> = CP &FF) and stqoc_j goes to stqb (patched only when the mode changes; initial state: clip)
_RZSP+=f"""stq_go:
LD HL,0x1100
LD A,(HL)
LD (HL),0
OR A
JR Z,stq_m0
stw_wh:
LD A,0
stq_m0:
stq_md:
CP 0
JR NZ,stq_mp
stq_m9:
LD A,({_SCOL})
LD C,A
LD D,HIGH zsm2
LD IX,4049
LD IY,4353
JP stqu0
stqoc_j:
JP stqb
stq_mp:
LD (stq_md+1),A
LD HL,rzsp_t1x
OR A
LD A,2
JR NZ,stq_m1
LD HL,stqb
LD A,0xFF
stq_m1:
LD (stqoc_j+1),HL
LD HL,stqcp0+1
LD DE,stqcp1-stqcp0
LD B,5
stq_ml:
LD (HL),A
ADD HL,DE
DJNZ stq_ml
CP 0xFF
JR Z,stq_m3
INC A
stq_m3:
LD (stqt+1),A
JR stq_m9
"""+''.join(f' ASSERT stqcp{_k+1}-stqcp{_k}==stqcp1-stqcp0\n' for _k in range(4))
# stqt<k> (CP 3, &FF in clip mode): a type-3 star through stq3 (L = y, E = x); stqx<k>: a split type-2 star
# through stqs2 (H = HIGH zrl, L = y, E = x).  Both keep C and D.
# (size) stqo<k> loads the star's y (L) and x (E) and calls the one shared dispatch stqoG (A = R_SS; stqt's operand
# patched once, not per slot; an empty slot, R_SS = 0, leaves first): ~7 calls/iter, +2 NOPs (type 3) / +5 NOPs
# (stqoc_j) a call, ~560 bytes less
_RZSP+="""stqoG:
stqt:
CP 0xFF
JP Z,stq3
LD D,A
LD B,L
JR stqoc_j
"""
for _k in range(5):
    _RZSP+=f"""stqo{_k}:
OR A
JP Z,stqu{_k+1}
LD L,(IY+{_k})
LD B,A
LD E,(IX+{21+_k})
LD A,B
CALL stqoG
LD D,HIGH zsm2
JP stqu{_k+1}
stqx{_k}:
CALL stqs2
JP stqu{_k+1}
"""
REC='''LD A,L
EXX
LD (HL),A
INC L
EXX
LD A,H
EXX
LD (HL),A
INC L
EXX
'''
_RZSP+="""; type 3, both rows in the window (y < CB) and not split: as rzsp_t1x's 2-row case; the second row at +&800, or
; at -&3800+64 when y is a character row's last (CPC layout: zrl/zrh are linear in y)
stq3:
LD A,L
stq3c:
CP 0
JR NC,stq3g
LD A,(DE)
OR A
JR Z,stq3g
LD B,A
LD H,HIGH zrl
LD A,E
RRCA
RRCA
AND 63
OR (HL)
INC H
LD H,(HL)
LD L,A
LD A,(HL)
OR A
JR NZ,stq3r
LD A,C
AND B
LD (HL),A
"""+REC+"""stq3r:
LD A,H
ADD A,8
JP M,stq3w
LD H,A
stq3p:
LD A,(HL)
OR A
RET NZ
LD A,C
AND B
LD (HL),A
"""+REC+"""RET
stq3w:
LD A,L
ADD A,64
LD L,A
LD A,H
ADC A,0xC8
LD H,A
JR stq3p
stq3g:
LD D,3
LD B,L
CALL rzsp_t1x
LD D,HIGH zsm2
RET
; type 2 split across two bytes (x AND 3 = 3), inside the window: rzsp_ps's one-row case
stqs2:
LD A,E
RRCA
RRCA
AND 63
OR (HL)
INC H
LD H,(HL)
LD L,A
LD A,(HL)
OR A
JR NZ,stqs2a
stqs2c:
LD (HL),0
"""+REC+"""stqs2a:
INC L
LD A,(HL)
OR A
RET NZ
stqs2d:
LD (HL),0
"""+REC+"""RET
"""
_RZSP+=f'''stqb:
LD A,E
rzsp_cl:
SUB 0
rzsp_cr:
CP 0
JP NC,rzsp_sl
LD A,B
rzsp_ct:
SUB 0
rzsp_cb:
CP 1
JP NC,rzsp_sl
BIT 0,D
JR NZ,rzsp_t1x
LD L,E
LD H,HIGH zsm2
LD A,(HL)
OR A
JR Z,rzsp_s2
LD D,A
rzsp_2:
LD L,B
LD H,HIGH zrl
LD A,E
RRCA
RRCA
AND 63
OR (HL)
INC H
LD H,(HL)
LD L,A
stq_r2:
LD A,(HL)
OR A
RET NZ
rzsp_ic:
LD A,0
AND D
LD (HL),A
LD A,L
EXX
LD (HL),A
INC L
EXX
LD A,H
EXX
LD (HL),A
INC L
EXX
RET
rzsp_s2:
LD D,0
JP rzsp_ps
; R_SS = &83 (40_logic: a respawned star with x outside 2..252): type 2 through the clipping body
stq_fl:
LD D,2
JP stqb
rzsp_1:
LD H,{_LM}
LD L,E
LD A,(HL)
LD H,{_RM}
AND (HL)
LD D,A
JR rzsp_2
; types 1 and 3 (type 3: two rows, the second at +&800 unless the first is a character row's last)
rzsp_t1x:
BIT 7,D
JR NZ,stq_fl
DEC D
JR Z,rzsp_1
LD L,E
LD H,HIGH zsm2
LD A,(HL)
OR A
JP Z,rzsp_split
LD D,A
LD A,B
rzsp_c3:
CP 0
JP NC,rzsp_sl3
; 3-row case, first row: inline copy of the one-row paint (rzsp_col = the patched colour, read by rzsp_split)
LD L,B
LD H,HIGH zrl
LD A,E
RRCA
RRCA
AND 63
OR (HL)
INC H
LD H,(HL)
LD L,A
LD A,(HL)
OR A
JR NZ,rzsp_3n
rzsp_col:
LD A,0
AND D
LD (HL),A
LD A,L
EXX
LD (HL),A
INC L
EXX
LD A,H
EXX
LD (HL),A
INC L
EXX
rzsp_3n:
INC B
LD A,H
ADD A,8
JP M,rzsp_2
LD H,A
JR stq_r2
; the general path (20's zstrow) for the star in D (type) E (x) B (y); keeps BC
rzsp_sl3:
LD D,3
rzsp_sl:
PUSH BC
LD A,D
LD (zsw_z),A
LD A,E
LD (zsw_x),A
LD A,B
LD (zsw_y),A
CALL uzsp_k
LD (zsp_k),A
EXX
LD (zsp_r),HL
EXX
CALL zstrow
LD A,(zsw_z)
CP 3
JR C,rzsp_s9
LD HL,zsw_y
INC (HL)
JR Z,rzsp_s9
CALL zstrow
rzsp_s9:
POP BC
EXX
LD HL,(zsp_r)
EXX
RET
rzsp_x:
EXX
LD A,L
EXX
LD HL,stw_sub+1
SUB (HL)
RRCA
AND 127
 ASSERT HIGH(LB5_99D2)==HIGH(LB5_99D2+1)
stw_kp:
LD (LB5_99D2),A
LD B,0
LD D,B
RET
; A = the record count: (HL' - base) / 2
uzsp_k:
EXX
LD A,L
EXX
stw_sub:
SUB 0
RRCA
AND 127
RET
stw_new:
LD HL,(10)
LD (stw_w0+1),HL
LD HL,(12)
LD (stw_w1+1),HL
LD A,(10)
LD (rzsp_cl+1),A
LD (zsw_cl+1),A
LD L,A
LD A,(11)
SUB L
JR NC,rzsp_w0
XOR A
rzsp_w0:
LD (rzsp_cr+1),A
LD A,(12)
LD (rzsp_ct+1),A
LD L,A
LD A,(13)
LD (rzsp_c3+1),A
LD (stq3c+1),A
INC A
SUB L
JR NC,rzsp_w1
XOR A
rzsp_w1:
LD (rzsp_cb+1),A
LD B,0
LD A,(10)
CP 3
JR NC,stw_n0
LD A,(11)
CP 253
JR C,stw_n0
LD A,(12)
CP 2
JR NC,stw_n0
LD A,(13)
CP 191
JR C,stw_n0
INC B
stw_n0:
LD A,B
LD (stw_wh+1),A
JP stw_c
stw_cnew:
LD (stw_cv+1),A
LD (rzsp_col+1),A
LD (rzsp_ic+1),A
LD C,A
AND 0x11
LD (stq_c11+1),A
LD (stqs2c+1),A
LD A,C
AND 0x88
LD (stq_c88+1),A
LD (stqs2d+1),A
JP stw_b
; two pixels split across bytes (x AND 3 = 3), inside the window: &11 in x's byte, &88 in the next, each only if
; its byte is wholly black (r_strow's split case).  rzsp_split: type 3 (2 rows); rzsp_s2: type 2.
rzsp_split:
LD A,B
LD HL,rzsp_c3+1
CP (HL)
JP NC,rzsp_sl3
LD D,1
rzsp_ps:
LD L,B
LD H,HIGH zrl
LD A,E
RRCA
RRCA
AND 63
OR (HL)
INC H
LD H,(HL)
LD L,A
LD A,(HL)
OR A
JR NZ,rzsp_pn
stq_c11:
LD A,0
LD (HL),A
LD A,L
EXX
LD (HL),A
INC L
EXX
LD A,H
EXX
LD (HL),A
INC L
EXX
rzsp_pn:
INC L
LD A,(HL)
OR A
JR NZ,rzsp_pz
stq_c88:
LD A,0
LD (HL),A
LD A,L
EXX
LD (HL),A
INC L
EXX
LD A,H
EXX
LD (HL),A
INC L
EXX
rzsp_pz:
DEC D
RET M
INC B
JR rzsp_ps
'''
_STAR=_STAR.replace('\nzsrec0:\n','\nALIGN 4,0\nzsrec0:\n')
# star records 4-aligned (zsrec1 = zsrec0+192, HL' moves by whole 2-byte records): INC L inside a record
# stsp: zsrec0 at page offset &40 so that zsrec0 (&40-&FF) and zsrec1 (the next page's &00-&BF) each sit in one page:
# every record pointer step (erase, plot, zstrow) is INC L
_stx=_STAR[:_i0]+_RZSP+_STAR[_i1:]
assert _stx.count('\nzsrec0:\nDS 192\nzsrec1:\nDS 192\n')==1
# zsm2: a 2-pixel star's mask at x (r_lm[x] AND r_rm[x+1 AND 255]; 0 = split across bytes), page aligned, ahead of the
# records (zsp_r..zsw_z then sit in the pad before zsrec0)
_zsm2=[snapbyte('B5',0x9E00+_x)&snapbyte('B5',0x9F00+((_x+1)&255)) for _x in range(256)]
_zsd='\nzsp_r:\nDW 0\nzsp_k:\nDB 0\nzsw_x:\nDB 0\nzsw_y:\nDB 0\nzsw_z:\nDB 0\n'
assert _stx.count(_zsd+'ALIGN 4,0\nzsrec0:\nDS 192\nzsrec1:\nDS 192\n')==1
# gD2: zsm2, the records and the star writer's variables are data chunks (link.py XDATA), not data in this code
# piece, so the link fills their alignment pads (an ALIGN 256 and the DS to zsrec0's &40 cost 102 bytes here):
# zsm2 LX_0100 (page aligned), zsrec0 LX_0240 (page offset &40), zsrec1 LX_0300, zsp_r..zsw_z LX_0401..LX_0405
_stx=_stx.replace(_zsd+'ALIGN 4,0\nzsrec0:\nDS 192\nzsrec1:\nDS 192\n','\n')
_zsren={'zsm2':'LX_0100','zsrec0':'LX_0240','zsrec1':'LX_0300','zsp_r':'LX_0401','zsp_k':'LX_0403','zsw_x':'LX_0404','zsw_y':'LX_0405','zsw_z':'LX_0406'}
_stx=_re.sub(r'\b('+'|'.join(_zsren)+r')\b',lambda m_:_zsren[m_[1]],_stx)
XDATA.append((0x0100,['LX_0100:']+['  DB '+','.join(str(v) for v in _zsm2[i:i+32]) for i in range(0,256,32)],False))
XDATA.append((0x0240,['LX_0240:','  DS 192,0'],True))
XDATA.append((0x0300,['LX_0300:','  DS 192,0'],False))
XDATA.append((0x0401,['LX_0401:','  DW 0','LX_0403:','  DB 0','LX_0404:','  DB 0','LX_0405:','  DB 0','LX_0406:','  DB 0'],False))
print('INC HL count',_stx.count('\nINC HL\n'))
_stx=_stx.replace('\nINC HL\n','\nINC L\n')   # (stq_pl's 'INC  HL' stay 16-bit: its pointer table and the operands it patches may cross a page; it runs once per mode change)
O('B5',0xB800,0xBABB,_stx)

# ---- r_drg: general disc row (repaint), E = row.  r_ov variables kept in memory (r_segw, compiled, shares them).
_OV=0xABC0
_v=lambda o: f'LB5_{_OV+o:04X}'
for _o in range(4,40): refs['B5'].add(_OV+_o)
refs['B5'].add(0xAACB)
_goL,_goR,_gdL,_gdR,_gnL,_gnR,_giL,_giR,_gwmn,_gwmx,_gdcol,_gcA,_gcB,_gsegs=[_v(o) for o in (4,5,6,7,8,9,10,11,12,13,14,35,36,38)]
def _p16(v0,v1):
    n=_nm(); rzslot(n+'+1',f'HIGH({v0})',f'HIGH({v1})')
    return f'DB 0x21\n{n}:\nDW {v0}\nADD HL,BC\n'
def _slp():
    n=_nm(); rzslot(n+'+1','0x14','0x17')
    return f'LD A,C\nADD A,0x35\nLD L,A\n{n}:\nLD H,0x14\n'
_RZG=f'''LD A,E
LD (23),A
LD C,E
LD A,255
LD ({_gwmn}),A
XOR A
LD ({_gwmx}),A
LD ({_gsegs}),A
BIT 0,C
LD A,(14)
JR Z,rzg_c1
LD A,(15)
rzg_c1:
LD ({_gdcol}),A
LD A,(LB5_AACB)
OR A
JR Z,rzg_dn
LD A,({_gdcol})
LD ({_gcA}),A
BIT 0,C
LD A,(0x17F6)
JR Z,rzg_c2
LD A,(0x17F7)
rzg_c2:
LD ({_gcB}),A
LD B,0x0E
LD A,(BC)
LD B,0
LD L,C
{_bdn()}CP (HL)
JR NZ,rzg_sg
ADD A,A
JR NZ,rzg_sg
LD A,({_gcA})
JR NC,rzg_c3
LD A,({_gcB})
rzg_c3:
LD ({_gdcol}),A
JR rzg_dn
rzg_sg:
LD A,1
LD ({_gsegs}),A
rzg_dn:
{_slp()}LD A,(HL)
LD ({_goL}),A
{_p16('0x1375','0x1675')}LD A,(HL)
LD ({_goR}),A
{_p16('0x11F5','0x14F5')}LD A,(HL)
LD ({_gdL}),A
{_p16('0x12B5','0x15B5')}LD A,(HL)
LD ({_gdR}),A
LD A,(10)
LD D,A
LD B,0x0F
LD A,(BC)
LD B,0
CP D
JR NC,rzg_n1
LD A,D
rzg_n1:
LD ({_gnL}),A
LD D,A
LD L,C
LD H,HIGH({_NDR})
LD A,(11)
CP (HL)
JR C,rzg_n2
LD A,(HL)
rzg_n2:
LD ({_gnR}),A
CP D
JR NC,rzg_n3
LD A,255
LD ({_gnL}),A
XOR A
LD ({_gnR}),A
rzg_n3:
LD A,({_goR})
LD HL,{_goL}
CP (HL)
JR C,rzg_ie
LD A,({_gdR})
LD HL,{_gdL}
CP (HL)
JR C,rzg_iw
LD HL,{_goL}
CP (HL)
JR C,rzg_iw
LD A,({_goR})
LD HL,{_gdL}
CP (HL)
JR C,rzg_iw
LD A,({_gdL})
LD HL,{_goL}
SUB (HL)
JR NC,rzg_t1
XOR A
rzg_t1:
LD E,A
LD A,({_goR})
LD HL,{_gdR}
SUB (HL)
JR NC,rzg_t2
XOR A
rzg_t2:
CP E
JR Z,rzg_us
JR C,rzg_us
LD A,({_gdR})
INC A
LD ({_giL}),A
LD A,({_goR})
LD ({_giR}),A
JR rzg_id
rzg_us:
LD A,E
OR A
JR Z,rzg_ie
LD A,({_goL})
LD ({_giL}),A
LD A,({_gdL})
DEC A
LD ({_giR}),A
JR rzg_id
rzg_iw:
LD A,({_goL})
LD ({_giL}),A
LD A,({_goR})
LD ({_giR}),A
JR rzg_id
rzg_ie:
LD A,255
LD ({_giL}),A
XOR A
LD ({_giR}),A
rzg_id:
LD HL,LB5_AAC4
LD E,(HL)
LD (HL),0
LD A,({_gsegs})
OR A
JR Z,rzg_dc0
LD D,0
LD A,E
OR A
JR Z,rzg_wh
LD HL,({_gnL})
PUSH HL
LD A,({_gdL})
LD HL,{_gnL}
CP (HL)
JR C,rzg_s1
LD (HL),A
rzg_s1:
LD A,({_gdR})
INC HL
CP (HL)
JR NC,rzg_s2
LD (HL),A
rzg_s2:
LD A,(23)
LD E,A
CALL LB5d_8784
POP HL
LD ({_gnL}),HL
JR rzg_nd
rzg_wh:
LD A,(23)
LD E,A
CALL LB5d_8784
JR rzg_nd
rzg_dc0:
LD A,({_gnR})
LD HL,{_gnL}
CP (HL)
JR C,rzg_nd
LD A,({_giR})
LD HL,{_giL}
CP (HL)
JR C,rzg_fu
LD HL,{_gnL}
CP (HL)
JR C,rzg_fu
LD A,({_gnR})
LD HL,{_giL}
CP (HL)
JR C,rzg_fu
LD A,({_gnL})
CP (HL)
JR NC,rzg_d2
LD C,A
LD A,(HL)
DEC A
LD E,A
LD A,({_gdcol})
LD D,A
CALL rzdw
rzg_d2:
LD A,({_giR})
LD HL,{_gnR}
CP (HL)
JR NC,rzg_nd
INC A
LD C,A
LD E,(HL)
LD A,({_gdcol})
LD D,A
CALL rzdw
JR rzg_nd
rzg_fu:
LD A,({_gnL})
LD C,A
LD A,({_gnR})
LD E,A
LD A,({_gdcol})
LD D,A
CALL rzdw
rzg_nd:
XOR A
LD (22),A
LD A,({_goR})
LD HL,{_goL}
CP (HL)
JR C,rzg_oe
LD A,({_gdR})
LD HL,{_gdL}
CP (HL)
JR C,rzg_de
LD A,({_goR})
INC A
LD HL,{_gdL}
CP (HL)
JR C,rzg_sep
LD A,({_gdR})
INC A
LD HL,{_goL}
CP (HL)
JR C,rzg_sep
LD A,({_goL})
LD HL,{_gdL}
CP (HL)
JR C,rzg_m1
LD A,(HL)
rzg_m1:
LD C,A
LD A,({_goR})
LD HL,{_gdR}
CP (HL)
JR NC,rzg_m2
LD A,(HL)
rzg_m2:
LD E,A
CALL rzbmn
JR rzg_fin
rzg_sep:
LD A,({_gdL})
LD C,A
LD A,({_gdR})
LD E,A
CALL rzbmn
rzg_de:
LD A,({_goL})
LD C,A
LD A,({_goR})
LD E,A
CALL rzbmn
JR rzg_fin
rzg_oe:
LD A,({_gdR})
LD HL,{_gdL}
CP (HL)
JR C,rzg_fin
LD C,(HL)
LD E,A
CALL rzbmn
rzg_fin:
LD A,(23)
LD C,A
LD B,0
{_slp()}LD A,({_gnL})
LD (HL),A
{_p16('0x1375','0x1675')}LD A,({_gnR})
LD (HL),A
{_p16('0x11F5','0x14F5')}LD (HL),255
{_p16('0x12B5','0x15B5')}LD (HL),0
LD A,(LB5_AACB)
OR A
JR Z,rzg_nb
LD E,C
LD D,0
CALL LB5_9639
rzg_nb:
LD A,({_gwmx})
LD L,C
LD H,0x1D
LD (HL),A
OR A
JR Z,rzg_nw
LD A,({_gwmn})
LD H,0x10
LD (HL),A
LD HL,LB5_99D6
LD A,C
CP (HL)
JR NC,rzg_w1
LD (HL),A
rzg_w1:
INC HL
CP (HL)
JR C,rzg_nw
LD (HL),A
rzg_nw:
LD E,C
LD D,0
LD B,0
RET
; rzbmn: black on [C, E] minus [nL, nR]
rzbmn:
LD D,0
LD HL,({_gnL})
LD A,H
CP L
JR C,rzdw
CP C
JR C,rzdw
LD A,E
CP L
JR C,rzdw
LD A,C
CP L
JR NC,rzbm2
PUSH DE
LD A,L
DEC A
LD E,A
CALL rzdw
POP DE
rzbm2:
LD A,({_gnR})
CP E
RET NC
INC A
LD C,A
LD D,0
; rzdw: r_dw natively: pixels C..E in colour D, wmin/wmax, R_XL/R_XR
rzdw:
LD L,C
LD H,E
LD (8),HL
LD HL,({_gwmn})
LD A,L
CP C
JR C,rzdw1
LD L,C
rzdw1:
LD A,H
CP E
JR NC,rzdw2
LD H,E
rzdw2:
LD ({_gwmn}),HL
LD A,(23)
LD L,A
JP rzs
'''
O('B5d',0x8A02,0x8C3F,'; zrl via zspan\n'+_RZG+_dum('OB5d_8A4A','OB5d_8C0E','OB5d_8A50','OB5d_8C13','OB5d_8A3E','OB5d_8C03','OB5d_8A44','OB5d_8C09','OB5d_8A26'))

# ---- r_segw: the new span r_nL..r_nR segment by segment in r_cA/r_cB (row RZ_Y).  E = segment start,
# D = its colour, IYH = boundary count.
def _sgb(i):
    # tables 0..2 are page-aligned: HL = table + C without B; table 3 (&1AC0) needs B = 0 (rzdw leaves B dirty)
    if i<3:
        assert _NDXT[i]&255==0
        ix=f'LD H,0x{_NDXT[i]>>8:02X}\nLD L,C\n'
    else:
        ix=f'LD B,0\nLD HL,{_NDXT[i]}\nADD HL,BC\n'
    rc='' if i==3 else 'LD A,(23)\nLD C,A\n'
    return f'''LD A,IYH
CP {i+1}
JP C,rzsg_last
{ix}LD A,(HL)
LD HL,{_gnL}
CP (HL)
JR Z,rzsg_f{i}
JR C,rzsg_f{i}
INC HL
CP (HL)
JR C,rzsg_s{i}
JP NZ,rzsg_last
rzsg_s{i}:
CP E
JR Z,rzsg_f{i}
LD C,E
LD E,A
PUSH DE
DEC E
CALL rzdw
POP DE
{rc}rzsg_f{i}:
LD A,D
rzsg_x{i}:
XOR 0
LD D,A
'''
_RZSG=f'''LD A,({_gnR})
LD HL,{_gnL}
CP (HL)
RET C
LD E,(HL)
LD A,(23)
LD C,A
LD A,({_gcA})
LD H,A
LD A,({_gcB})
XOR H
{''.join(f'LD (rzsg_x{i}+1),A{chr(10)}' for i in range(4))}XOR H
LD D,A
LD B,0x0E
LD A,(BC)
ADD A,A
JR C,rzsg_c
LD D,H
rzsg_c:
RRCA
LD IYH,A
JP Z,rzsg_last
{_sgb(0).split(chr(10),3)[3]}{''.join(_sgb(i) for i in range(1,4))}rzsg_last:
LD A,D
LD (22),A
LD C,E
LD A,({_gnR})
LD E,A
JP rzdw
'''
O('B5d',0x8784,0x880F,'; zrl via zspan\n'+_RZSG)

# ---- r_dla / r_dlb: one-colour disc rows C .. A-1 (r_dlb: rows may be dirty)
def _rzl(d):
    p=f'rzl{d}'
    n=_nm(); rzslot(n+'+1',_RZSR[0]>>8,_RZSR[1]>>8)
    dchk=('LD B,0\n'+_p16('0x11F5','0x14F5')+f'LD A,(HL)\nINC A\nJR NZ,{p}_gd\n') if d else ''
    gd=f'''{p}_gd:
LD E,C
LD D,0
LD H,0x0F
LD L,C
LD A,(HL)
AND (IX+0x60)
INC A
JR NZ,{p}_gg
CALL LB5_B5C0
JR {p}_rl
{p}_gg:
CALL LB5d_8A02
{p}_rl:
LD A,(23)
LD C,A
LD B,0
JR {p}_nx
''' if d else ''
    return f'''CP C
RET C
RET Z
LD (rzl{d}_e+1),A
LD A,(10)
LD (rz2_cl+1),A
LD A,(11)
LD (rz2_cr+1),A
LD A,C
ADD A,{_RZSR[0]&255}
LD IXL,A
{n}:
LD A,{_RZSR[0]>>8}
ADC A,0
LD IXH,A
{p}_lp:
{dchk}LD B,0x0F
LD A,(BC)
CP (IX+0x60)
JR NZ,{p}_ch
LD L,C
LD H,HIGH({_NDR})
LD A,(HL)
CP (IX-0x60)
JR NZ,{p}_ch
{p}_nx:
INC C
INC IX
{p}_e:
LD A,0
CP C
JR NZ,{p}_lp
LD B,0
LD D,B
RET
{p}_ch:
LD A,C
LD (23),A
RRCA
LD A,(14)
JR NC,{p}_c
LD A,(15)
{p}_c:
LD IYH,A
LD B,0
CALL rz2
JR {p}_nx
{gd}'''
O('B5d',0x8846,0x88B2,'; zrl via zspan\n'+_rzl(0)+'LB5d_8870:\n'+_rzl(1)+_dum('OB5d_8854','OB5d_885C','OB5d_8878','OB5d_8881','OB5d_8889','OB5d_889E'))

# ---- R_SETBUF: 20_raster.py's operand patching, then this file's per-buffer slots
def _rzsetbuf():
    # every slot's buffer-1 value is its buffer-0 value + 3 (the per-buffer arrays are &300 apart), and R_SETBUF
    # only gets here when the buffer changes: so each slot steps by +3 (to buffer 1) or -3 (to buffer 0).
    for n,v0,v1 in rzbuf:
        if isinstance(v0,int): assert v1-v0==3,(n,v0,v1)
    t=''.join(f'LD HL,{n}\nLD A,(HL)\nADD A,D\nLD (HL),A\n' for n,v0,v1 in rzbuf)
    return ('AND 1\nLD HL,LB5_99C9\nCP (HL)\nRET Z\nLD (HL),A\nLD C,A\n'+_patch('B5',0x9668,0x975F)+
            'LD D,3\nLD A,C\nOR A\nJR NZ,rzsb1\nLD D,0xFD\nrzsb1:\n'+t+'LD D,0\nJP LB5_9813\n')

# (keep last: every rzslot above must exist before this)
O('B5',0x9660,0x9762,_rzsetbuf())
