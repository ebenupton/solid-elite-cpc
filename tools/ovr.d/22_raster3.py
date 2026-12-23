# Native Z80 disc renderer, third generation (label prefix sz).  Exec'd after 21_raster2.py, whose helpers and
# rzslot list it uses.  The two-colour row loop (r_dmb's rows without a dirty extent) is rewritten around a
# strip writer with the row's screen base patched in once per changed row (szw), and the one-colour rows handled
# inline; the rarer row kinds still go to 21's rzp / rzq.
import re as _re

# ---- szw: pixels C..E (C <= E) of the current row in colour D.  Row base: szw_b (LD HL operand, set per row).
# Clobbers A, B, C, E, H, L; keeps D, IX, IY and the shadow set.
_SZW_RUN='LD (HL),D\nINC L\n'*63
# szw_1: one byte; A = (C OR 3) - E = 3 - (E AND 3): the mask (pixels C AND 3 .. E AND 3) from page A of szm1t
# (szm1t + k: entry x = r_lm[x] AND r_rm[3-k]), one lookup instead of r_lm's and r_rm's.  szm1t is r_lm (LB5_9E00)
# and the three pages after it (end of this file)
_SZW=f'''szw_1:
ADD A,HIGH(LB5_9E00)
LD B,A
LD A,(BC)
LD E,A
LD A,D
XOR (HL)
AND E
XOR (HL)
LD (HL),A
RET
szw:
szw_b:
LD HL,0
szw_h:
LD B,L
LD A,(BC)
LD L,A
LD A,C
OR 3
SUB E
JR NC,szw_1
szw_m:
CP 0xFC
JR C,szw_r
LD B,{_LM}
LD A,(BC)
LD B,A
LD A,D
XOR (HL)
AND B
XOR (HL)
LD (HL),A
INC L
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
szw_r:
RRCA
AND 0x7E
LD (szw_j+1),A
LD B,{_LM}
LD A,(BC)
LD B,A
LD A,D
XOR (HL)
AND B
XOR (HL)
LD (HL),A
INC L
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
INC H
LD H,(HL)
LD L,A
LD (szw_b+1),HL
'''
# row C's screen base into HL only (for szwx, which takes HL = the strip's first byte)
_SZBASEX=_SZBASE.replace('LD (szw_b+1),HL\n','')
_SZBASE=_SZBASE.replace('LD H,HIGH zrl\nLD L,C\nLD A,(HL)\nINC H\n','LD H,HIGH szyp\nLD L,C\nLD A,(HL)\nLD H,HIGH(zrl)+1\n')
# ---- szwx: szw as a row's last strip, entered with HL = the screen byte of C (base OR C>>2), C..E, colour D;
# leaves to the next row (C = row from IXL) instead of returning.
_SZWX_EXIT='LD A,IXL\nSUB 0xD4\nLD C,A\nINC IX\nJP szm_lp\n'
_szwx_i=_SZW.index('szw:\n'); _szwx_j=_SZW.index('LD A,C\nOR 3\nSUB E\n')
_szwx_k=_SZW.index('szw_r:\n')
_SZWX=(_SZW[:_szwx_i]+'szw:\n'+_SZW[_szwx_j:_szwx_k]).replace('szw','szwx').replace('RET\n',_SZWX_EXIT)+_SZW[_szwx_k:].replace('szw_','szwx_').replace('RET\n',_SZWX_EXIT)
assert _SZWX.count(_SZWX_EXIT)==3
# (Grind5) szwx_r: its own copy of szw_r's run (exit to the next row), no CALL / RET
# A = the one-colour row C's colour (NDN bit 7: colour B; row parity: even / odd).  Clobbers B.  (Grind4) From
# szcol: two pages, row -> R_DCE / R_DCO by parity (page 0) and R_DBE / R_DBO (page 1), remade by the r_dmb
# set-up only when those four bytes change (planet <-> sun); a one-colour row's NDN is 0 or &80, so RLCA = page.
_szcn=[0]
def _szcol():
    _szcn[0]+=1; p=f'szc{_szcn[0]}'
    return f'''LD B,0x0E
LD A,(BC)
RLCA
ADD A,HIGH(szcol)
LD B,A
LD A,(BC)
'''

# ---- the loop over rows without a dirty extent: C = row, B = 0, IX = R_DISCR(buf) + &60 + row.
rzslot('szx1+1','HIGH(LB5_9000)','HIGH(LB5_9300)')
_SZM=f'''szm_go:
LD A,(szm_e+1)
LD (szm_e2+1),A
LD L,A
LD A,(szx1+1)
LD H,A
LD A,(HL)
CPL
LD H,0x0E
LD E,(HL)
LD (HL),A
LD A,E
LD (szm_sv+1),A
CALL szm_lp
LD A,(szm_e+1)
LD L,A
LD H,0x0E
szm_sv:
LD (HL),0
RET
szm_e:
DB 0,0
szm_nx:
INC C
INC IX
szm_lp:
LD B,0x0E
LD A,(BC)
LD L,C
szx1:
LD H,HIGH(LB5_9000)
CP (HL)
JP NZ,szm_ch
ADD A,A
JP NZ,szm_nz
INC B
LD H,HIGH({_NDR})
LD E,(HL)
LD A,(BC)
LD D,A
LD B,(IX+0x60)
CP B
JR NZ,sz1_c
LD A,(IX-0x60)
CP E
JR Z,szm_nx
LD H,A
JP tzr
sz1_c:
JP tzl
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
; (raster R4) both spans there: they are apart (tzl / tzr / sz1_cf take every overlapping pair, and with the spans
; inside CL..CR, below, sz1_d changes none; was sz1's own overlapping-spans strips, ~120 bytes)
JR sz1_ap
szm_rl:
LD C,IYL
JP szm_nx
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
; count 1..3, the same count and colour (A = 2 count)
; (L = C throughout: szm_lp's LD L,C; the _ndx loads below need no LD L,C of their own)
szm_nz:
LD D,A
INC B
LD A,(BC)
CP (IX+0x60)
JR NZ,szm_spc
LD H,HIGH({_NDR})
LD A,(HL)
CP (IX-0x60)
JR NZ,szm_spc
{_ndx(0).replace('LD L,C'+chr(10),'')}{_bdx(0,'CP (HL)').replace('LD L,C'+chr(10),'')}JP NZ,tz_b1
LD A,D
CP 4
JR C,szm_nx
{_ndx(1).replace('LD L,C'+chr(10),'')}{_bdx(1,'CP (HL)').replace('LD L,C'+chr(10),'')}JP NZ,tz_b2
LD A,D
CP 6
JR C,szm_nx
{_ndx(2).replace('LD L,C'+chr(10),'')}{_bdx(2,'CP (HL)')}JP Z,szm_nx
szm_chb:
LD L,C
JP szq3c
szm_spc:
LD A,D
CP 4
JP C,szq1c
JP Z,szq2c
JP szq3c
szm_ch:
LD E,A
LD A,C
szm_e2:
CP 0
RET Z
LD D,(HL)
JP szg
'''
# ---- szq: two-colour row, the same count c (1, 2) and colour, both spans there.  The new edges in the shadow set
# (N0 = left end, N1..Nc boundaries, N(c+1) = the end after the right end), the old boundaries in IYH / IYL, the old
# ends read from IX as they are reached; the strips (in order, so WL = the first's x0, WR = the last's x1, kept in
# H' / L') through szw in the main set.  span: the ends may have moved (else only the boundaries did).
def _szq(c,span):
    p=f'szq{c}{"c" if span else "s"}'
    N=['B','C','D','E','H'][:c+2]
    OI=['IYH','IYL','(szo3)']
    if c<3: WL='CP H\nJR NC,$+3\nLD H,A\nEXX\nLD C,A\n'
    else: WL='EXX\nLD C,A\nLD HL,szwl3\nCP (HL)\nJR NC,$+3\nLD (HL),A\n'
    def col(sg):
        if sg<0 or sg>c: return 'LD D,0\n'
        return f'LD A,(szc{sg&1})\nLD D,A\n'
    # the span heads (szq{c}c) are only reached from szm_spc, with L = C (szm_lp's LD L,C): no LD L,C of their own
    t=f"""{p}:
LD A,C
LD (szqrow+1),A
{_SZBASE.replace('LD L,C'+chr(10),'',1) if span else _SZBASE}BIT 0,C
LD HL,(szcae)
JR Z,$+5
LD HL,(szcao)
LD B,0x0E
LD A,(BC)
LD B,0
RLA
JR NC,$+5
LD A,L
LD L,H
LD H,A
LD (szc0),HL
"""
    if span and c<3:
        # build the edge set directly in the shadow set (row in L'); T = N[c+1] is the scratch until its own load
        T=N[c+1]
        t+='LD A,C\nEXX\nLD L,A\nLD H,0x0F\nLD B,(HL)\n'
        for j in range(1,c+1): t+=f'LD H,{_NDX[j-1]>>8}\nLD {N[j]},(HL)\n'
        for j in range(1,c+1):
            b=_bdx(j-1,f'LD {T},(HL)')
            assert b.count('\nLD L,C\n')==1
            t+=f'LD A,{N[j]}\n'+b.replace('\nLD L,C\n','\n')+f'LD (HL),A\nLD {OI[j-1]},{T}\n'
        t+=f'LD H,HIGH({_NDR})\nLD {T},(HL)\nINC {T}\nLD HL,0xFF00\n'
    else:
        t+=('INC B\nLD A,(BC)\nLD B,0\n' if span else 'LD A,(IX+0x60)\n')+'EXX\nLD B,A\nEXX\n'
        for j in range(1,c+1):
            t+=(_ndx(j-1) if j==1 else _ndx(j-1).replace('\nLD L,C\n','\n',1))+f'EXX\nLD {N[j]},A\nEXX\n'+_bdx(j-1,'LD E,(HL)').replace('\nLD L,C\nLD E,(HL)\n','\nLD E,(HL)\n')+'LD (HL),A\n'+(f'LD {OI[j-1]},E\n' if j<3 else 'LD A,E\nLD (szo3),A\n')
        t+=(f'LD L,C\nLD H,HIGH({_NDR})\nLD A,(HL)\nINC A\n' if span else 'LD A,(IX-0x60)\nINC A\n')
        t+=(f'EXX\nLD {N[c+1]},A\nLD HL,0xFF00\n' if c<3 else 'LD E,A\nLD A,255\nLD (szwl3),A\nLD A,E\nEXX\nLD H,A\nLD L,0\n')
    if span: t+=f'{p}_go:\n'
    for j in (range(0,c+2) if span else range(1,c+1)):
        Nj=N[j]
        if j==0: t+='LD A,(IX+0x60)\n'
        elif j==c+1: t+='LD A,(IX-0x60)\nINC A\n'
        else: t+=f'LD A,{OI[j-1]}\n'
        zt=f'{p}_z' if span and j==c+1 else f'{p}_n{j}'
        t+=f"CP {Nj}\nJR Z,{zt}\n"+("LD (IX+0x60),B\n" if j==0 else "")+f"JR NC,{p}_l{j}\n"
        if j>=1: t+=f"CP {N[j-1]}\nJR C,{p}_f{j}\n{p}_w{j}:\n"
        # j=0 (span only) runs with WL = H' = 0xFF (both szq{c}c_go entries load HL,0xFF00), so min(H,A) = A
        wl=WL if (j or c>=3) else 'LD H,A\nEXX\nLD C,A\n'
        t+=wl+f"EXX\nLD A,{Nj}\nDEC A\nLD L,A\nEXX\nLD E,A\n{col(j-1)}CALL szw\nEXX\n"
        t+=(('LD (IX-0x60),L\n'+('LD A,(szwl3)\nLD H,A\n' if c==3 else '')+'LD A,L\nOR A\nJP NZ,szq_wr\nJP szq_x\n') if span and j==c+1 else f"JR {p}_n{j}\n")
        if j>=1: t+=f"{p}_f{j}:\nLD A,{N[j-1]}\nCP {Nj}\nJR C,{p}_w{j}\nJR {p}_n{j}\n"
        if j<=c: t+=f"{p}_k{j}:\nLD A,{N[j+1]}\nCP {Nj}\nJR NZ,{p}_m{j}\nJR {p}_n{j}\n"
        t+=f"{p}_l{j}:\n"
        if j<=c: t+=f"CP {N[j+1]}\nJR NC,{p}_k{j}\n{p}_m{j}:\n"
        t+=f"DEC A\nLD L,A\nEXX\nLD E,A\nEXX\nLD A,{Nj}\n"+wl+f"{col(j)}CALL szw\nEXX\n{p}_n{j}:\n"
    if span: t+=f'LD A,{N[c+1]}\nDEC A\nLD (IX-0x60),A\n{p}_z:\n'
    if c==3: t+='LD A,(szwl3)\nLD H,A\n'
    t+='LD A,L\nOR A\nJP NZ,szq_wr\nJP szq_x\n'
    return t
# (szq1s / szq2s: dead, tz1s / tz2s took their rows; szm_chb is reached with count 3 only)
# (raster) szq3s (count 3, span unchanged) gone: szq3c does those rows too (its end steps find nothing to draw)
_SZQ=_szq(1,True)+_szq(2,True)+_szq(3,True)+"""szo3:
DB 0
szwl3:
DB 0
szq_wr:
szqrow:
LD C,0
LD B,0x1D
LD (BC),A
LD B,0x10
LD A,H
LD (BC),A
LD A,C
EXX
LD C,A
JP szm_nx
szq_x:
EXX
LD A,(szqrow+1)
LD C,A
JP szm_nx
szg_rz:
CALL rzp
JP szm_rl
szgok:
DB 0
szgnk:
DB 0
szgv:
DB 0
szgcf:
DB 0
szgk:
DB 0
szgO:
DS 4
szgN:
DS 8
ALIGN 4
szcae:
DB 0,0
szcao:
DB 0,0
szc0:
DB 0
szc1:
DB 0
"""
# ---- szg: two-colour row whose count or left colour changed (C = row, B = 0, D = BDN, E = NDN).  The edge lists
# are made alike (raster_strips.asm: a virtual boundary at the left end of the list with fewer if the colours there
# differ, then padding with the end) into szgO / szgN, then szq's chain for k = 1, 2.  Anything else: rzp.
_SZG=f'''szg:
LD H,HIGH(szpt)
LD L,D
LD A,(HL)
LD L,E
OR (HL)
JP NZ,szg_x
LD A,(IX+0x60)
INC A
JP Z,tzoe
LD B,0x0F
LD A,(BC)
LD B,0
INC A
JR Z,szg_rz
LD A,D
XOR E
RLA
JP C,szg_nk2
szg_v:
LD L,C
{_bdn()}LD (HL),E
LD A,C
LD (szqrow+1),A
LD H,HIGH zrl
LD A,(HL)
INC H
LD H,(HL)
LD L,A
LD (szw_b+1),HL
LD A,D
AND 3
JR Z,szg_oz
{_bdx(0,'LD A,(HL)')}LD IYH,A
LD A,D
AND 2
JR Z,szg_oy
{_bdx(1,'LD A,(HL)')}LD IYL,A
JR szg_o9
szg_nk:
LD A,H
CP L
JR C,szg_v
LD A,L
CP 2
JR C,szg_v
JP szg3
szg_oz:
LD A,(IX-0x60)
INC A
LD IYH,A
JR szg_oyl
szg_k12:
AND 3
CP L
JR C,szg_k1
EXX
LD D,C
LD C,B
EXX
JR NZ,$+3
INC A
LD L,A
LD A,D
JR szg_cc
szg_k1:
LD A,IYH
LD IYL,A
LD A,(IX+0x60)
LD IYH,A
LD A,E
JR szg_cc
szg_oy:
LD A,(IX-0x60)
INC A
szg_oyl:
LD IYL,A
szg_o9:
LD L,C
LD H,HIGH({_NDR})
LD A,(HL)
INC A
EXX
LD C,A
LD D,A
LD E,A
EXX
LD A,(BC)
EXX
LD B,A
EXX
LD A,E
AND 7
JR Z,szg_n9
DEC A
{_ndx(0)}{_bdx(0,'LD (HL),A')}EXX
LD C,A
EXX
JR Z,szg_n9
{_ndx(1)}{_bdx(1,'LD (HL),A')}EXX
LD D,A
EXX
szg_n9:
LD A,E
AND 7
LD L,A
LD A,D
XOR E
RLA
LD A,D
JR C,szg_k12
AND 3
CP L
JR C,$+3
LD L,A
LD A,E
szg_cc:
LD E,L
RLA
BIT 0,C
JR NZ,szg_od
LD HL,(szcae)
JR NC,$+5
LD A,L
LD L,H
LD H,A
LD (szc0),HL
LD A,E
DEC A
EXX
LD HL,0xFF00
JP Z,szq1c_go
JP szq2c_go
szg_od:
LD HL,(szcao)
JR NC,$+5
LD A,L
LD L,H
LD H,A
LD (szc0),HL
LD D,L
DEC E
EXX
LD HL,0xFF00
JP Z,szq1c_go
JP szq2c_go
'''

# (raster R5) a tz row's old boundaries were stored with the same span (count, colour and ends unchanged), and
# PC_ROWS (30_planet) keeps every boundary inside it: L < b <= R.  So the old boundary needs no clamp to L (moving
# right: max(L, old) = old) or to R + 1 (moving left: min(R + 1, old) = old), and tz1s's "nothing to draw" tests
# (old >= new, old = new: the boundary moved, so never) go; tz2's k1 / k2 (the clamp's own empty cases) with them.
# ---- tz1s / tz2s: two-colour rows, span and count (1, 2) and colour unchanged, a boundary moved (szq1s / szq2s
# semantics, without the generic edge chain).  Row back from IX (IXL = &D5 + row for both buffers).
_TZPAIR="""LD B,0x0E
LD A,(BC)
RLA
BIT 0,C
LD HL,(szcae)
JR Z,$+5
LD HL,(szcao)
"""
_TZS=f"""tz_b1:
LD E,A
LD A,D
CP 4
JR Z,tz2s
JP NC,szq3c
LD A,E
LD E,(HL)
LD (HL),A
LD D,A
CP E
JR C,tz1s_l
LD A,E
LD E,D
DEC E
LD D,A
LD A,E
JR Z,tz1s_a
LD B,0x1D
LD (BC),A
LD B,0x10
LD A,D
LD (BC),A
tz1s_a:
LD B,0x0E
LD A,(BC)
RLCA
AND 1
ADD A,HIGH(szcol)
LD B,A
LD A,(BC)
LD B,A
{_SZBASEX}LD A,D
RRCA
RRCA
AND 63
LD C,D
LD D,B
OR L
LD L,A
JP szwx
tz1s_l:
DEC E
LD A,E
JR Z,tz1s_b
LD B,0x1D
LD (BC),A
LD B,0x10
LD A,D
LD (BC),A
tz1s_b:
LD B,0x0E
LD A,(BC)
RLCA
AND 1
XOR 1
ADD A,HIGH(szcol)
LD B,A
LD A,(BC)
LD B,A
{_SZBASEX}LD A,D
RRCA
RRCA
AND 63
LD C,D
LD D,B
OR L
LD L,A
JP szwx
tz_b2:
LD A,D
CP 4
JP NZ,szq3c
LD H,{_NDX[0]>>8}
LD E,(HL)
tz2s:
LD B,0x0E
LD A,(BC)
RLA
LD A,C
RLA
AND 3
ASSERT (LOW(szcae)&3)==0
ASSERT HIGH(szcae)==HIGH(szcae+3)
ADD A,LOW(szcae)
EXX
LD L,A
LD H,HIGH(szcae)
LD C,(HL)
XOR 1
LD L,A
LD B,(HL)
EXX
LD A,E
LD IYH,A
{_bdx(0,'LD E,(HL)').replace('LD L,C'+chr(10),'')}LD (HL),A
LD H,{_NDX[1]>>8}
LD A,(HL)
LD IYL,A
{_bdx(1,'LD D,(HL)').replace('LD L,C'+chr(10),'')}LD (HL),A
LD H,HIGH zrl
LD A,(HL)
INC H
LD H,(HL)
LD L,A
LD (szw_b+1),HL
LD A,E
CP IYH
JR Z,tz2_z1
JR C,tz2_r1
CP IYL
JR NC,tz2_c1
tz2_d1:
DEC A
LD E,A
EXX
LD L,A
LD A,IYH
LD H,A
EXX
LD A,D
EXX
LD E,A
LD A,B
EXX
LD D,A
LD C,IYH
CALL szw
JR tz2_n1
tz2_c1:
LD A,IYL
CP IYH
JR NZ,tz2_d1
JR tz2_z1
tz2_z1:
LD A,D
EXX
LD HL,0xFF00
LD E,A
EXX
JR tz2_n1x
tz2_r1:
LD C,A
tz2_e1:
EXX
LD H,A
LD A,IYH
DEC A
LD L,A
EXX
LD E,A
LD A,D
EXX
LD E,A
LD A,C
EXX
LD D,A
CALL szw
tz2_n1:
EXX
LD A,E
EXX
tz2_n1x:
CP IYL
JR Z,tz2_n2
JR C,tz2_r2
tz2_d2:
DEC A
LD E,A
EXX
LD L,A
LD A,IYL
CP H
JR NC,$+3
LD H,A
LD A,C
EXX
LD D,A
LD C,IYL
CALL szw
LD A,IXL
SUB 0xD5
LD C,A
LD B,0x1D
EXX
LD A,H
EXX
LD D,A
EXX
LD A,L
EXX
OR A
JR Z,tz2_x
LD (BC),A
LD B,0x10
LD A,D
LD (BC),A
JP szm_nx
tz2_r2:
CP IYH
JR NC,$+4
LD A,IYH
CP IYL
JR NC,tz2_n2
LD C,A
EXX
CP H
JR NC,$+3
LD H,A
LD A,IYL
DEC A
LD L,A
EXX
LD E,A
EXX
LD A,B
EXX
LD D,A
CALL szw
tz2_n2:
LD A,IXL
SUB 0xD5
LD C,A
EXX
LD A,L
EXX
OR A
JR Z,tz2_x
LD B,0x1D
LD (BC),A
EXX
LD A,H
EXX
LD D,A
LD B,0x10
LD (BC),A
JP szm_nx
tz2_x:
EXX
LD A,H
EXX
LD D,A
JP szm_nx
"""
_SZQ=_SZQ.replace('LD A,(BC)\nLD B,0\n','LD A,(BC)\n')
_SZG=_SZG.replace('LD A,(BC)\nLD B,0\n','LD A,(BC)\n')
# szq colour cache: szw keeps D, so D (szw set) = szc0 from the set-up / szg on lets the szc0 strips that can come
# before any other colour (j=0's right-hand strip, j=1's left-hand strip) skip the reload; j=0's colour-0 strip
# restores it.  (D is dead at szq_x: szm_nx's paths write it before reading, or RET to szm_go where it is dead.)
assert _SZQ.count('LD (szc0),HL\n')==3 and _SZG.count('LD (szc0),HL\nLD A,E\n')==1
_SZQ=_SZQ.replace('LD (szc0),HL\n','LD (szc0),HL\nLD D,L\n')
_SZG=_SZG.replace('LD (szc0),HL\nLD A,E\nDEC A\n','LD (szc0),HL\nLD D,L\nDEC E\n')
# szg3: szg's rows whose edge lists, made alike, have three boundaries (a count of 3, or a virtual boundary making
# 3): the lists built for szq3c's chain (N0..N4 in B'..H', old boundaries IYH / IYL / szo3, WL in szwl3, WR in L')
# instead of rzp's general path.  n = 4, or a virtual boundary making 4: rzp (rs_ov: a repaint).
# szg's head tests szpt[BDN] OR szpt[NDN] (non-zero: BDN = &40, or a count of 3 or more) before the old checks; the rows
# it flags take the full sequence (szg_x), the cd rows get szg_nk's H = old count, L = new count (szg_nk2).
_SZG+=f'''szg_x:
LD A,D
CP 0x40
JP Z,szr
LD A,(IX+0x60)
INC A
JP Z,tzoe
LD B,0x0F
LD A,(BC)
INC A
JP Z,szg_rz
LD A,E
AND 7
CP 3
JR NC,szg_n3
LD L,A
LD A,D
AND 3
CP 3
JR NC,szg_o3
LD H,A
LD A,D
XOR E
RLA
JP C,szg_nk
JP szg_v
szg_nk2:
LD A,E
AND 7
LD L,A
LD A,D
AND 3
LD H,A
JP szg_nk
'''
_SZG+=f'''szg_n3:
JP NZ,szr
LD A,D
XOR E
RLA
JR NC,szg3
LD A,D
AND 3
CP 3
JP NC,szr
JR szg3
szg_o3:
szg3:
LD L,C
{_bdn()}LD (HL),E
LD A,C
LD (szqrow+1),A
LD H,HIGH zrl
LD A,(HL)
INC H
LD H,(HL)
LD L,A
LD (szw_b+1),HL
LD A,(IX-0x60)
INC A
LD IYH,A
LD IYL,A
LD (szo3),A
LD A,D
AND 3
JR Z,szg3_o9
{_bdx(0,'LD A,(HL)')}LD IYH,A
LD A,D
AND 3
CP 2
JR C,szg3_o9
{_bdx(1,'LD A,(HL)')}LD IYL,A
LD A,D
AND 3
CP 3
JR C,szg3_o9
{_bdx(2,'LD A,(HL)')}LD (szo3),A
szg3_o9:
LD L,C
LD H,HIGH({_NDR})
LD A,(HL)
INC A
EXX
LD C,A
LD D,A
LD E,A
LD H,A
EXX
LD B,0x0F
LD A,(BC)
EXX
LD B,A
EXX
LD A,E
AND 7
JR Z,szg3_n9
{_ndx(0)}{_bdx(0,'LD (HL),A')}EXX
LD C,A
EXX
LD A,E
AND 7
CP 2
JR C,szg3_n9
{_ndx(1)}{_bdx(1,'LD (HL),A')}EXX
LD D,A
EXX
LD A,E
AND 7
CP 3
JR C,szg3_n9
{_ndx(2)}{_bdx(2,'LD (HL),A')}EXX
LD E,A
EXX
szg3_n9:
LD A,D
XOR E
RLA
JR NC,szg3_cs
LD A,E
AND 7
LD L,A
LD A,D
AND 3
CP L
JR C,szg3_vo
EXX
LD E,D
LD D,C
LD C,B
EXX
LD A,D
JR szg3_cc
szg3_vo:
LD A,IYL
LD (szo3),A
LD A,IYH
LD IYL,A
LD A,(IX+0x60)
LD IYH,A
szg3_cs:
LD A,E
szg3_cc:
RLA
BIT 0,C
LD HL,(szcae)
JR Z,$+5
LD HL,(szcao)
JR NC,$+5
LD A,L
LD L,H
LD H,A
LD (szc0),HL
LD D,L
LD A,255
LD (szwl3),A
EXX
LD L,0
JP szq3c_go
'''
# szr: szg's rows that rzp would hand to r_drg (old count unknown = 4 boundaries last time, or 4 new, or a virtual
# boundary making 4), the row clean (szm's loop): r_drg's repaint for a clean row with boundaries, natively -- the
# new span (clamped to CL..CR) segment by segment (r_segw), the old span less the new black (r_bmn), WL..WR = the
# union of the strips, sl/sr = the clamped span, r_bstore.  A new span empty (or empty after the clamp): rzp.
_SZG+=f'''szr:
LD A,E
LD (szr_nd),A
LD B,0x0F
LD A,(BC)
CP 0xFF
JP Z,szg_rz
LD D,A
LD A,(10)
CP D
JR C,$+3
LD D,A
LD L,C
LD H,HIGH({_NDR})
LD E,(HL)
LD A,(11)
CP E
JR NC,$+3
LD E,A
LD A,E
CP D
JP C,szg_rz
LD L,(IX+0x60)
LD H,(IX-0x60)
LD (IX+0x60),D
LD (IX-0x60),E
LD A,L
LD (szr_ol),A
LD A,H
LD (szr_or),A
LD A,D
LD (szr_nl),A
LD A,E
LD (szr_nr),A
LD A,H
CP L
JR C,szr_w1
LD A,D
CP L
JR C,$+3
LD A,L
AND 0xFC
LD B,0x10
LD (BC),A
LD A,E
CP H
JR NC,$+3
LD A,H
OR 3
LD B,0x1D
LD (BC),A
JR szr_w9
szr_w1:
LD A,D
AND 0xFC
LD B,0x10
LD (BC),A
LD A,E
OR 3
LD B,0x1D
LD (BC),A
szr_w9:
{_SZBASE}LD A,E
EXX
LD C,A
EXX
LD A,D
EXX
LD D,A
EXX
LD H,0x18
LD L,C
LD A,(HL)
LD (szr_b),A
INC H
LD A,(HL)
LD (szr_b+1),A
INC H
LD A,(HL)
LD (szr_b+2),A
LD B,0
LD L,0xC0
ADD HL,BC
LD A,(HL)
LD (szr_b+3),A
BIT 0,C
LD HL,(szcae)
JR Z,$+5
LD HL,(szcao)
LD A,(szr_nd)
RLA
JR NC,$+5
LD A,L
LD L,H
LD H,A
LD D,L
LD A,H
LD IYL,A
LD A,(szr_nd)
AND 7
EXX
LD E,A
LD HL,szr_b
szr_lp:
LD A,E
OR A
JR Z,szr_lx
DEC E
LD A,(HL)
INC HL
; (raster R5) a boundary is inside the span (PC_ROWS: L < x <= R): no x <= L (flip only) or x > R (stop) case
szr_s2:
CP D
JR Z,szr_fx
EX AF,AF'
LD A,D
EXX
LD C,A
EX AF,AF'
EXX
LD D,A
EXX
DEC A
LD E,A
CALL szw
EXX
szr_fx:
EXX
LD A,D
LD D,IYL
LD IYL,A
EXX
JR szr_lp
szr_lx:
LD A,D
LD B,C
EXX
LD C,A
EXX
LD A,B
EXX
LD E,A
CALL szw
LD A,(szr_ol)
LD C,A
LD A,(szr_or)
LD E,A
CP C
JR C,szr_bx
LD A,(szr_nr)
CP C
JR C,szr_bw
LD A,E
LD HL,szr_nl
CP (HL)
JR C,szr_bw
LD A,C
CP (HL)
JR NC,szr_b2
LD A,(HL)
DEC A
PUSH DE
LD E,A
LD D,0
CALL szw
POP DE
szr_b2:
LD A,(szr_nr)
CP E
JR NC,szr_bx
INC A
LD C,A
LD D,0
CALL szw
JR szr_bx
szr_bw:
LD D,0
CALL szw
szr_bx:
LD A,IXL
SUB 0xD5
LD C,A
LD L,C
LD A,(szr_nd)
ADD A,A
CP 8
{_bdn()}JR C,szr_s3
LD (HL),0x40
JR szr_x
szr_s3:
LD A,(szr_nd)
LD (HL),A
LD A,(szr_b)
{_bdx(0,'LD (HL),A')}LD A,(szr_b+1)
{_bdx(1,'LD (HL),A')}LD A,(szr_b+2)
{_bdx(2,'LD (HL),A')}szr_x:
LD A,IXL
SUB 0xD4
LD C,A
INC IX
JP szm_lp
szr_nd:
DB 0
szr_nl:
DB 0
szr_nr:
DB 0
szr_ol:
DB 0
szr_or:
DB 0
szr_b:
DB 0,0,0,0
'''
_SZQ,_szk=_re.subn(r'LD A,\(szc0\)\nLD D,A\n(CALL szw\nEXX\nszq\dc_n0:\n)',r'\1',_SZQ); assert _szk==3
_SZQ,_szk=_re.subn(r'LD A,\(szc0\)\nLD D,A\n(CALL szw\nEXX\nJR szq\d[cs]_n1\n)',r'\1',_SZQ); assert _szk==3
_SZQ,_szk=_re.subn(r'(LD D,0\nCALL szw\n)(EXX\nJR szq\dc_n0\n)',r'\1LD A,(szc0)\nLD D,A\n\2',_SZQ); assert _szk==3
# szq2c j=2: old<new (C) is the common case; test C first and move the w2/f2/k2 chunk out of line (after w3's JP szq_x)
_q2h='szq2c_n1:\nLD A,IYL\nCP D\nJR Z,szq2c_n2\nJR NC,szq2c_l2\n'
assert _SZQ.count(_q2h)==1 and _SZQ.count('JP szq_x\nszq2c_f3:\n')==1
_q2i=_SZQ.index(_q2h)+len(_q2h); _q2j=_SZQ.index('szq2c_l2:\n',_q2i); _q2c=_SZQ[_q2i:_q2j]
assert _q2c.startswith('CP C\nJR C,szq2c_f2\nszq2c_w2:\n') and _q2c.endswith('JR szq2c_n2\n')
_SZQ=_SZQ[:_q2i-len(_q2h)]+'szq2c_n1:\nLD A,IYL\nCP D\nJR C,szq2c_c2\nJR Z,szq2c_n2\n'+_SZQ[_q2j:]
_SZQ=_SZQ.replace('JP szq_x\nszq2c_f3:\n','JP szq_x\nszq2c_c2:\n'+_q2c+'szq2c_f3:\n')
_SZQ+=_SZG+_TZS

# ---- tzoe: two-colour row, no old span, one new boundary (rzp_oe / r_segw's semantics: the raw new span drawn
# segment by segment, DISCL/DISCR = the raw new ends, WL..WR = the span when written).  Else szg_rz.
_TZOE=f"""tzoe:
LD B,0x0F
LD A,(BC)
INC A
JP Z,szg_rz
LD A,E
AND 7
CP 1
JP NZ,szg_rz
{_TZPAIR}JR NC,$+5
LD A,L
LD L,H
LD H,A
PUSH HL
LD L,C
{_bdn()}LD (HL),E
{_ndx(0)}LD IYH,A
{_bdx(0,'LD (HL),A')}{_SZBASE}LD B,0x0F
LD A,(BC)
LD (IX+0x60),A
LD D,A
LD L,C
LD H,HIGH({_NDR})
LD A,(HL)
LD (IX-0x60),A
LD E,A
POP HL
; (raster R5) count 1: L < b <= R, so the new span is there and R > 0 (no empty / R = 0 case)
LD B,0x1D
LD (BC),A
LD B,0x10
LD A,D
LD (BC),A
tzoe_w:
; (raster R5) the boundary is inside the new span (PC_ROWS: L < b <= R): both strips are always there
tzoe_s:
LD A,E
LD IYL,A
PUSH HL
LD C,D
LD A,IYH
DEC A
LD E,A
LD D,L
CALL szw
POP HL
LD A,IYH
LD C,A
LD A,IYL
LD E,A
LD D,H
CALL szw
tzoe_x:
LD A,IXL
SUB 0xD5
LD C,A
JP szm_nx
"""
_SZQ+=_TZOE

# ---- tzr / tzl: one-colour rows with only the right (left) end moved, both spans there, the clip a no-op
# (the one end that did not move was clipped already; the other is checked against CL / CR).  sz1's semantics.
_TZ1=f"""tzr_d:
JP sz1_d
tzr:
tzr_cr:
LD A,0
CP E
JR C,tzr_d
tzrf:
LD A,H
CP D
JR C,tzr_d
LD A,E
CP D
JR C,tzr_d
LD (IX-0x60),E
CP H
JR C,tzr_b
OR 3
LD B,0x1D
LD (BC),A
LD A,H
INC A
LD D,A
AND 0xFC
LD B,0x10
LD (BC),A
{_SZBASEX}LD B,0x0E
LD A,(BC)
RLCA
ADD A,HIGH(szcol)
LD B,A
LD A,(BC)
tzr_cx:
LD C,D
LD D,A
LD A,C
RRCA
RRCA
AND 63
OR L
LD L,A
JP szwx
tzr_b:
LD A,H
OR 3
LD B,0x1D
LD (BC),A
LD A,E
INC A
LD D,A
AND 0xFC
LD B,0x10
LD (BC),A
LD E,H
{_SZBASEX}LD C,D
LD D,0
LD A,C
RRCA
RRCA
AND 63
OR L
LD L,A
JP szwx
tz_d1:
JP sz1_d
tz_d2:
JP tzl_1
tzl:
LD A,D
tzl_cl:
CP 0
JR C,tz_d1
LD H,(IX-0x60)
LD A,E
CP H
JR Z,tz_d2
tzl_cr:
LD A,0
CP E
JR C,tz_d1
LD L,(IX+0x60)
LD A,E
CP D
JP C,sz1_d
LD A,H
CP L
JP C,sz1_d
CP D
JR C,tz_d1
LD A,E
CP L
JR C,tz_d1
LD (IX-0x60),E
LD (IX+0x60),D
CP H
JR NC,tzh_ge
LD A,H
OR 3
LD B,0x1D
LD (BC),A
LD A,D
CP L
JR C,$+3
LD A,L
AND 0xFC
LD B,0x10
LD (BC),A
LD A,L
LD IYL,A
LD A,E
INC A
LD E,H
LD H,HIGH szyp
LD L,C
LD C,A
LD A,(HL)
LD H,HIGH(zrl)+1
LD H,(HL)
LD L,A
PUSH HL
CALL szk_h
LD A,D
CP IYL
JR NC,tzb_lb2
LD A,IXL
SUB 0xD5
LD C,A
LD B,0x0E
LD A,(BC)
RLCA
ADD A,HIGH(szcol)
LD B,A
LD A,(BC)
LD C,D
LD D,A
LD A,IYL
DEC A
LD E,A
POP HL
JP szwt_h
tzb_lb2:
DEC A
LD E,A
LD C,IYL
POP HL
JP szkt_h
tzh_ge:
OR 3
LD B,0x1D
LD (BC),A
LD A,D
CP L
JR C,$+3
LD A,L
AND 0xFC
LD B,0x10
LD (BC),A
LD A,L
LD IYL,A
{_szcol()}LD IYH,D
LD D,A
LD A,H
INC A
LD H,HIGH szyp
LD L,C
LD C,A
LD A,(HL)
LD H,HIGH(zrl)+1
LD H,(HL)
LD L,A
PUSH HL
CALL szw_h
LD A,IYH
CP IYL
JR NC,tzb_lb
LD C,A
LD A,IYL
DEC A
LD E,A
POP HL
JP szwt_h
tzb_lb:
DEC A
LD E,A
LD A,IYL
LD C,A
POP HL
JP szkt_h
tzl_1:
LD L,B
CP D
JP C,sz1_d
LD A,E
CP L
JP C,sz1_d
LD (IX+0x60),D
LD A,D
CP L
JR NC,tzl_b
LD A,L
DEC A
LD E,A
OR 3
LD B,0x1D
LD (BC),A
LD A,D
AND 0xFC
LD B,0x10
LD (BC),A
{_SZBASEX}{_szcol()}LD C,D
LD D,A
LD A,C
RRCA
RRCA
AND 63
OR L
LD L,A
JP szwx
tzl_b:
LD A,D
DEC A
LD E,A
OR 3
LD B,0x1D
LD (BC),A
LD A,L
LD D,A
AND 0xFC
LD B,0x10
LD (BC),A
{_SZBASEX}LD C,D
LD D,0
LD A,C
RRCA
RRCA
AND 63
OR L
LD L,A
JP szwx
"""
# tzl's hot head moved into sz1_c (tzl's only entry, JP tzl): no JP tzl, and its exits to sz1_d become JRs
_tzh_old='''tz_d2:
JP tzl_1
tzl:
LD A,D
tzl_cl:
CP 0
JR C,tz_d1
LD H,(IX-0x60)
LD A,E
CP H
JR Z,tz_d2
tzl_cr:
LD A,0
CP E
JR C,tz_d1
LD L,(IX+0x60)
LD A,E
CP D
JP C,sz1_d
LD A,H
CP L
JP C,sz1_d
'''
assert _TZ1.count(_tzh_old)==1 and _SZM.count('sz1_c:\nJP tzl\nsz1_d:\n')==1
# sz1_cf (the no-clip head, 11.5x/iter) sits right before tzl and falls into it (no JP tzl): szjc is a patched
# JP NZ (1 NOP more when not taken, 17x/iter; 3 less a sz1_cf pass)
_TZ1=_TZ1.replace(_tzh_old,'''tz_d2f:
JP tzl_1
sz1_cf:
LD H,(IX-0x60)
LD A,E
CP H
JR Z,tz_d2f
LD L,B
CP D
JR C,tz_d1
LD A,H
tzl:
''')
# (Grind4) no 'old empty' test (or < ol) before tzl: an empty old span (ol = 255, or = 0) fails tzl's disjoint tests
# (or < nl, nr < ol) unless nl = 0 and nr = 255, where tzl's two strips write exactly sz1_on's span and WL/WR.
# The three bytes it took are NOPs after the JP (szcae's alignment).
_SZM=_SZM.replace('sz1_c:\nJP tzl\nsz1_d:\n','''sz1_c:
tzl_cl:
CP 0
JR C,sz1_d
LD H,(IX-0x60)
LD A,E
CP H
JR Z,tz_d2
tzl_cr:
LD A,0
CP E
JR C,sz1_d
LD L,B
LD A,E
CP D
JR C,sz1_d
LD A,H
JP tzl
NOP
NOP
NOP
NOP
tz_d2:
JP tzl_1
sz1_d:
''')
_SZQ+=_TZ1
# splice it into 21's r_dmb (keeping its set-up, dirty split and dirty-row loop)
_i0=_RZM.index('rzm0_lp:'); _i1=_RZM.index('rzm1_lp:')
# hot-loop layout: szm_nz's block just before szm_nx and szm_ch just after the loop body (after JP tzr), so the
# loop's two early exits can be JR (not taken 2 NOPs instead of JP's 3; taken 3 either way)
_szj=_SZM.index('; count 1..3, the same count and colour'); _szk=_SZM.index('szm_ch:\n')
_szt=_SZM[:_szj]
# szq_wr (the hot exit of every szq strip: 22.8x/iter) moved to fall through into szm_nx, dropping its JP szm_nx.
# It goes right after szm_spc's unconditional JP szq3c; JR NZ,szm_nz (szm_lp -> szm_nz) grows from -115 to -127.
_szw0=_SZQ.index('szq_wr:\n'); _szw1=_SZQ.index('szq_x:\n')
_SZQW=_SZQ[_szw0:_szw1]
assert _SZQW.count('JP szm_nx\n')==1 and _SZQW.endswith('LD C,A\nJP szm_nx\n'),_SZQW
_SZQW=_SZQW.replace('JP szm_nx\n','')
_SZQ=_SZQ[:_szw0]+_SZQ[_szw1:]
assert _SZM[_szj:_szk].endswith('JP szq3c\n')
# szg moved so szm_ch falls through into it (drops JP szg, 14.25x/iter); szg_rz goes just before szm_ch (in reach of
# szg's JRs).  szg_rz / szm_ch / szg go after tz_d2 (sz1_c follows JP tzr directly), and the sz1_c block's four
# JR C,sz1_d (5.2x/iter taken) go via the trampoline sz1_dt.  szg is 260 bytes (a multiple of 4): szcae's
# ASSERT (LOW(szcae)&3)==0 still holds after it moves by that much.
_szgr='szg_rz:\nCALL rzp\nJP szm_rl\n'
assert _SZQ.count(_SZG)==1 and _SZQ.count(_szgr)==1 and _szt.count('JR C,sz1_d\n')==3 and _SZM[_szk:].endswith('LD D,(HL)\nJP szg\n')
_SZQ=_SZQ.replace(_SZG,'').replace(_szgr,'')
_szt=_szt.replace('JR C,sz1_d\n','JR C,sz1_dt\n')
for _sza,_szb in (('szm_nx:\n',_SZM[_szj:_szk]+_SZQW+'szm_nx:\n'),('JP tzl_1\nsz1_d:\n','JP tzl_1\nsz1_dt:\nJP sz1_d\n'+_szgr+_SZM[_szk:-len('JP szg\n')]+_SZG+'sz1_d:\n'),
                  ('JP NZ,szm_ch\nADD A,A\nJP NZ,szm_nz\n','JR NZ,szm_ch\nADD A,A\nJR NZ,szm_nz\n')):
    assert _szt.count(_sza)==1,_sza; _szt=_szt.replace(_sza,_szb)
_SZM=_szt
# (Grind6 rows) no-clip entries: when f_discs computed the rows with the disc inside the window horizontally
# (fzfast: cx-r >= CL, cx+r <= CR, published as RWS_FAST), every span nl..nr of rows NDT..NDB (and the empty
# rows the fill makes) is inside CL..CR, so sz1_c's two clip tests and tzr's never branch: the r_dmb set-up
# points szm_lp's JR NZ,sz1_c at sz1_cf (sz1_c without them) and its JP tzr at tzrf (after tzr's test), and
# makes sz1_d's first two bytes (LD A,D : CP) a JR over its clamps to sz1_f (LD A,D : CP put back otherwise).
RWS_FAST=0x18FF     # fixed RAM (free low RAM after R_NDX0): 1 = the disc rows are inside CL..CR (60_frame fzfast)
assert _SZM.count('CP B\nJR NZ,sz1_c\n')==1 and _SZM.count('LD H,A\nJP tzr\n')==1 and _SZM.count('JP tzl_1\nsz1_dt:\n')==1
_SZM=_SZM.replace('CP B\nJR NZ,sz1_c\n','CP B\nszjc:\nJP NZ,sz1_c\n').replace('LD H,A\nJP tzr\n','LD H,A\nszjr:\nJP tzr\n')
_SZMT=(_RZM[:_i0]+_SZM+_RZM[_i1:]).replace('CALL rzm0_lp','CALL szm_go').replace('(rzm0_e+1)','(szm_e+1)')
_SZMT=_SZMT.replace('LD A,(10)\nLD (rz2_cl+1),A\n','LD A,(10)\nLD (rz2_cl+1),A\nLD (sz_cl+1),A\nLD (sz_cl2+1),A\n')
_SZMT=_SZMT.replace('LD A,(11)\nLD (rz2_cr+1),A\n','LD A,(11)\nLD (rz2_cr+1),A\nLD (sz_cr+1),A\n')
assert 'sz_cl2+1' in _SZMT and 'sz_cr+1' in _SZMT
_SZMT=_SZMT.replace('LD A,(11)\nLD (rz2_cr+1),A\n','LD HL,(14)\nLD DE,(szck0)\nOR A\nSBC HL,DE\nJR NZ,szcol_go\nLD HL,(0x17F6)\nLD DE,(szck1)\nSBC HL,DE\nszcol_go:\nCALL NZ,szcol_rb\nLD A,(11)\nLD (rz2_cr+1),A\n',1)
assert 'szcol_rb' in _SZMT
_SZMT=_SZMT.replace('LD (sz_cl2+1),A\n','LD (sz_cl2+1),A\nLD (tzl_cl+1),A\n',1).replace('LD (sz_cr+1),A\n','LD (sz_cr+1),A\nLD (tzr_cr+1),A\nLD (tzl_cr+1),A\n',1)
assert 'tzr_cr+1' in _SZMT
_SZMT=_SZMT.replace('LD (tzl_cr+1),A\n',f'''LD (tzl_cr+1),A
LD A,({RWS_FAST})
OR A
LD HL,sz1_c
JR Z,$+5
LD HL,sz1_cf
LD (szjc+1),HL
LD HL,tzr
JR Z,$+5
LD HL,tzrf
LD (szjr+1),HL
LD HL,0xFE7A
JR Z,$+5
LD HL,0x18+256*(sz1_f-sz1_d-2)
LD (sz1_d),HL
ASSERT sz1_f-sz1_d-2<128
''',1)
# peephole: L = row already (an _ndx's LD L,C / LD A,(HL)) before an _bdx's LD H / LD L,C
_tzt=_re.sub(r'(LD L,C\nLD A,\(HL\)\n)(rzx\d+:\nLD H,[^\n]+\n)LD L,C\n',r'\1\2','; zrl via zspan\n'+_SZMT+_SZQ+_SZW+_SZWX+_dum(*_RZOLD))
# x>>2 through a table (szqx, page-aligned in this block: same segment as its users) where B is free:
# LD B,HIGH(szqx) / LD A,(BC) (4) for LD A,C / RRCA / RRCA / AND 63 (5).  (DS (-$)&255: link.py sizes a DS as 255)
assert _tzt.count('LD A,C\nRRCA\nRRCA\nAND 63\n')==4,_tzt.count('LD A,C\nRRCA\nRRCA\nAND 63\n')
def _szlm(x): return ((0xF0>>(x&3))&0xF0)|(0x0F>>(x&3))
def _szrm(x): return ((0xF0<<(3-(x&3)))&0xF0)|((0x0F<<(3-(x&3)))&0x0F)

# (parity/layout) SZQ4: Grind5's speed tables as they were before wr9 (szqx's four pages and the szyp page: 960 bytes of
# bank 7, -2 NOPs a strip and the row bases by one table read).  wr9 took them out for the stock 6128's bank 7; with
# bank 7's overflow in fixed RAM (tools/link.py _b7xauto) there is room again.  SZQ4=0 (env) is wr9's form.
import os as _os4
# (integration) default 0: parity/disc's layers (tzl, sz1_f, the strips' masks) are written on wr9's form (the row base
# from the zrl pair, L inside the row's 64 bytes), and the merged code needs the 960 bytes
_SZQ4=_os4.environ.get('SZQ4','0')!='0'
_tzt=_tzt.replace('LD A,C\nRRCA\nRRCA\nAND 63\n','LD B,HIGH(szqx)\nLD A,(BC)\n')+'szq_blk:\nDS (-$)&255,0\nszqx:\n'+''.join('DB '+','.join(str(64*k+((16*r+i)>>2)) for i in range(16))+'\n' for k in range(4 if _SZQ4 else 1) for r in range(16))+'szyp:\n'+''.join('DB '+','.join(f'HIGH(szqx)+{((16*r+i)>>3)&3}' for i in range(16))+'\n' for r in range(16))+'szpt:\n'+''.join('DB '+','.join(str(int(bool(x&0x40) or (x&7)>=3)) for x in range(16*r,16*r+16))+'\n' for r in range(16))+'szcol:\nDS 512,0\n'
# ---- szk: szw for a black strip (the sites that loaded D = 0): the masked bytes are old AND NOT mask, no colour
# read; the whole bytes through its own run of LD (HL),A (A = 0).  Keeps D (its callers no longer load D = 0).  The
# row base is szw's (LD HL,(szw_b+1)).  szkx: the same as a row's last strip (szwx's exit).
_SZKM=f'''LD A,(BC)
CPL
AND (HL)
LD (HL),A
'''
# the two-byte and run paths' masks: r_lm / r_rm (fixed, B5 &9E00/&9F00) and CPL (inverted copies szilm/szirm were
# 1 NOP a mask faster: 512 bytes for ~37 NOPs/it, dropped for space)
assert all(snapbyte('B5',0x9E00+x)==_szlm(x) and snapbyte('B5',0x9F00+x)==_szrm(x) for x in range(256)), 'r_lm/r_rm'
_SZK=f'''szk_1:
ADD A,HIGH(LB5_9E00)
LD B,A
{_SZKM}RET
szk:
LD HL,(szw_b+1)
szk_h:
LD B,L
LD A,(BC)
LD L,A
LD A,C
OR 3
SUB E
JR NC,szk_1
szk_m:
CP 0xFC
JR C,szk_r
LD B,HIGH(LB5_9E00)
{_SZKM}INC L
LD B,HIGH(LB5_9F00)
LD C,E
{_SZKM}RET
szk_r:
RRCA
AND 0x7E
LD (szk_j+1),A
LD B,HIGH(LB5_9E00)
{_SZKM}INC L
XOR A
szk_j:
JR $
'''+'LD (HL),A\nINC L\n'*63+f'''szk_l:
LD B,HIGH(LB5_9F00)
LD C,E
{_SZKM}RET
'''
_szk_i=_SZK.index('szk:\n'); _szk_j=_SZK.index('LD A,C\nOR 3\nSUB E\n'); _szk_k=_SZK.index('szk_r:\n')
_SZKX=(_SZK[:_szk_i]+'szk:\n'+_SZK[_szk_j:_szk_k]).replace('szk','szkx').replace('RET\n',_SZWX_EXIT)+_SZK[_szk_k:].replace('szk_','szkx_').replace('RET\n',_SZWX_EXIT)
assert _SZKX.count(_SZWX_EXIT)==3
# black sites: LD D,0 then a strip -> szk (D is not needed after any of them: audited; tzl's second black strip,
# tzb_lb2, ran on that D = 0 and goes to szk too); szq's reload of D = szc0 after its j = 0 black strip stays.
# tzl's right-end strip (nr+1 .. or, black) keeps D = nl through szk: the left end's test reads D, not IYH
_n=_tzt.count('LD D,0\nCALL szw\n'); assert _n==11,_n
_tzt=_tzt.replace('LD D,0\nCALL szw\n','CALL szk\n')
assert _tzt.count('LD D,0\nJP szw\n')==0
_a='LD C,D\nLD D,0\nLD B,HIGH(szqx)\nLD A,(BC)\nOR L\nLD L,A\nJP szwx\n'
assert _tzt.count(_a)==2,_tzt.count(_a)
_tzt=_tzt.replace(_a,'LD C,D\nLD B,HIGH(szqx)\nLD A,(BC)\nOR L\nLD L,A\nJP szkx\n')
# szq's j = 0 black strip: D = szc0 at every szq*_go entry (the heads and szg set D = L), and szk keeps D: no reload
assert _tzt.count('CALL szk\nLD A,(szc0)\nLD D,A\n')==3
_tzt=_tzt.replace('CALL szk\nLD A,(szc0)\nLD D,A\n','CALL szk\n')
# szwt / szkt: szw / szk as a row's last strip (a strip then the next row: szwx's exit), the row base from szw_b's
# operand, falling into szwx / szkx: no CALL / RET, and the sz1 paths' JR szm_rl exit (C = IYL = row) goes too
_szxe=_SZWX_EXIT
_n=[_tzt.count(x) for x in ('CALL szw\n'+_szxe,'CALL szk\n'+_szxe,'CALL szw\nJR szm_rl\n','CALL szk\nJR szm_rl\n')]
assert _n==[0,0,1,1],_n
_tzt=_tzt.replace('CALL szw\n'+_szxe,'JP szwt\n').replace('CALL szk\n'+_szxe,'JP szkt\n')
_tzt=_tzt.replace('CALL szw\nJR szm_rl\n','JP szwt\n').replace('CALL szk\nJR szm_rl\n','JP szkt\n')
_i=_tzt.index('szq_blk:\nDS (-$)&255,0\nszqx:')
_tzt=_tzt[:_i]+_SZK+_SZKX+_tzt[_i:]
_szth='LD HL,(szw_b+1)\nLD B,L\nLD A,(BC)\nLD L,A\n'
assert _tzt.count('\nszwx:\n')==1 and _tzt.count('\nszkx:\n')==1
_tzt=_tzt.replace('\nszwx:\n','\nszwt:\n'+_szth.replace('LD B,L','szwt_h:\nLD B,L')+'szwx:\n').replace('\nszkx:\n','\nszkt:\n'+_szth.replace('LD B,L','szkt_h:\nLD B,L')+'szkx:\n')
# szcol's remake (cold: planet <-> sun): keys, szcae / szcao, the two pages (rows 0..191, even / odd)
_tzt+='''szcol_rb:
PUSH BC
LD HL,(14)
LD (szck0),HL
LD A,L
LD (szcae),A
LD A,H
LD (szcao),A
EX DE,HL
LD HL,szcol
CALL szcol_f
LD HL,(0x17F6)
LD (szck1),HL
LD A,L
LD (szcae+1),A
LD A,H
LD (szcao+1),A
EX DE,HL
LD HL,szcol+256
CALL szcol_f
POP BC
RET
szcol_f:
LD B,96
szcol_l:
LD (HL),E
INC L
LD (HL),D
INC L
DJNZ szcol_l
RET
szck0:
DW 0
szck1:
DW 0
'''
_a='LD H,HIGH zrl\nLD A,(HL)\nINC H\nLD H,(HL)\nLD L,A\nLD (szw_b+1),HL\n'
_n=_tzt.count(_a); assert _n==3,_n
_tzt=_tzt.replace(_a,'LD H,HIGH szyp\nLD A,(HL)\nLD H,HIGH(zrl)+1\nLD H,(HL)\nLD L,A\nLD (szw_b+1),HL\n')
_a='LD B,HIGH zrl\nLD A,(BC)\nLD (szw_b+1),A\nINC B\nLD A,(BC)\nLD (szw_b+2),A\n'
_n=_tzt.count(_a); assert _n==0,_n
_tzt=_tzt.replace(_a,'LD B,HIGH szyp\nLD A,(BC)\nLD (szw_b+1),A\nLD B,HIGH(zrl)+1\nLD A,(BC)\nLD (szw_b+2),A\n')
assert 'szw_b' not in _tzt.replace('LD (szw_b+1),HL','').replace('LD (szw_b+1),A','').replace('LD (szw_b+2),A','').replace('LD HL,(szw_b+1)','').replace('szw_b:','')
# (Grind5) szw's row base operand holds H = the row's high byte, L = the page of szqx for its low byte: szqx is four pages
# (page k: k*64 + x>>2, page 0 the old x>>2 table), szyp[row] = HIGH(szqx) + (row>>3 AND 3); the strip's first byte is
# then LD B,L / LD A,(BC) / LD L,A (no OR).  _SZBASEX's users (real base in HL, OR L) still read page 0.
# (Grind5) szq1c / szq2c chain in two copies: A (nothing written yet: WL = the first strip's x0, LD H,A without the min
# test; its end, reached with no strip, goes straight to szq_x) and B (after the first strip: WL fixed, no min test; its
# end goes straight to szq_wr).  Every strip in A continues at B's matching n<j>; B starts at n0 (its j = 0 is dead).
# (Grind5) szwx/szkx tails: the strip's first byte from szyp/zrh and the szqx page (B), not the real base OR x>>2
_bx='LD H,HIGH zrl\nLD L,C\nLD A,(HL)\nINC H\nLD H,(HL)\nLD L,A\n'
_ny='LD H,HIGH szyp\nLD L,C\nLD C,D\n'
_nz='LD H,HIGH(zrl)+1\nLD H,(HL)\nLD A,(BC)\nLD L,A\n'
for _o,_r,_c in ((_bx+'LD A,D\nRRCA\nRRCA\nAND 63\nLD C,D\nLD D,B\nOR L\nLD L,A\nJP szwx\n',_ny+'LD D,B\nLD B,(HL)\n'+_nz+'JP szwx\n',2),
                 (_bx+'LD B,0x0E\nLD A,(BC)\nRLCA\nADD A,HIGH(szcol)\nLD B,A\nLD A,(BC)\ntzr_cx:\nLD C,D\nLD D,A\nLD B,HIGH(szqx)\nLD A,(BC)\nOR L\nLD L,A\nJP szwx\n',
                  'LD B,0x0E\nLD A,(BC)\nRLCA\nADD A,HIGH(szcol)\nLD B,A\nLD A,(BC)\n'+_ny+'LD D,A\nLD B,(HL)\n'+_nz+'JP szwx\n',1),
                 (_bx+'LD B,0x0E\nLD A,(BC)\nRLCA\nADD A,HIGH(szcol)\nLD B,A\nLD A,(BC)\nLD C,D\nLD D,A\nLD B,HIGH(szqx)\nLD A,(BC)\nOR L\nLD L,A\nJP szwx\n',
                  'LD B,0x0E\nLD A,(BC)\nRLCA\nADD A,HIGH(szcol)\nLD B,A\nLD A,(BC)\n'+_ny+'LD D,A\nLD B,(HL)\n'+_nz+'JP szwx\n',1),
                 (_bx+'LD C,D\nLD B,HIGH(szqx)\nLD A,(BC)\nOR L\nLD L,A\nJP szkx\n',_ny+'LD B,(HL)\n'+_nz+'JP szkx\n',2)):
    _n=_tzt.count(_o); assert _n==_c,(_n,_o); _tzt=_tzt.replace(_o,_r)
assert 'tzr_cx' not in _tzt
def _szqab(t,c,sp=True):
    p=f'szq{c}{"c" if sp else "s"}'; q=p+'B'
    if c<3: i=t.index(f'\n{p}_go:\n')+1; j=t.index(f'\nszq{c+1}c:\n',i)+1
    else: i=t.index(f'\n{p}_go:\n' if sp else f'\n{p}:\n')+1; j=t.index('\nszo3:\n',i)+1
    A=t[i:j]
    B=_re.sub(rf'\b{p}_',q+'_',A)
    j0=0 if sp else 1
    B=B[B.index(f'{q}_n{j0}:\n'):]
    if c<3:
        _mn='CP H\nJR NC,$+3\nLD H,A\n'; _ma='LD H,A\n'; _w=''
    else:
        _mn='LD HL,szwl3\nCP (HL)\nJR NC,$+3\nLD (HL),A\n'; _ma='LD (szwl3),A\n'; _w='LD A,(szwl3)\nLD H,A\n'
    assert A.count(_mn)>=2*c
    A=A.replace(_mn,_ma); B=B.replace(_mn,'')
    _end=_w+'LD A,L\nOR A\nJP NZ,szq_wr\nJP szq_x\n'
    ne=2 if sp else 1
    assert A.count(_end)==ne and B.count(_end)==ne,(A.count(_end),B.count(_end))
    B=B.replace(_end,_w+'LD A,L\nJP szq_wr\n')
    if sp: A=A.replace('LD (IX-0x60),L\n'+_end,'LD (IX-0x60),L\n'+_w+'LD A,L\nJP szq_wr\n')
    assert A.count(_end)==1; A=A.replace(_end,'JP szq_x\n')
    n=0
    for w in ('szw','szk'):
        for k in range(c+2):
            for o,r in ((f'CALL {w}\nEXX\nJR {p}_n{k}\n',f'CALL {w}\nEXX\nJP {q}_n{k}\n'),(f'CALL {w}\nEXX\n{p}_n{k}:\n',f'CALL {w}\nEXX\nJP {q}_n{k}\n{p}_n{k}:\n')):
                n+=A.count(o); A=A.replace(o,r)
    assert n==A.count('CALL sz')-(1 if sp else 0),(n,A.count('CALL sz'))
    return t[:i]+A+B+t[j:]
_tzt=_szqab(_szqab(_tzt,1),2)
# (Grind5) szq3c / szq3s likewise (WL in szwl3: A stores it at the first strip, B never compares; the heads' szwl3 = 255
# is dead now: szg3 still sets it before JP szq3c_go, harmlessly)
_tzt=_szqab(_tzt,3)
_a='INC A\nLD E,A\nLD A,255\nLD (szwl3),A\nLD A,E\nEXX\nLD H,A\nLD L,0\n'
assert _tzt.count(_a)==1,_tzt.count(_a); _tzt=_tzt.replace(_a,'INC A\nEXX\nLD H,A\nLD L,0\n')
# (data role) the table block reordered, its unread entries holding code: szqx (4 pages), szpt, szyp, szcol (2, last;
# szm1t is r_lm with three pages after it, below).  szpt is read at BDN / NDN only (0..4 OR bit 7, or &40 OR bit 7:
# raster.asm R_BDN0 / R_NDN): its entries 5..&3F and &41..&7F hold six small routines of this override (no relative
# jump in or out of them, entered only by JP / CALL, each run ending in an unconditional transfer: moved whole); szyp
# and szcol are read at rows 0..191 only, so szcol's second page ends at row 191 and the code after the block starts
# there.  The ';-' lines keep link.py from splitting the block after a RET / JP inside it (it splits only before a
# label).
def _cutblk(t,lab):
    i=t.index('\n'+lab+':\n')+1
    L=t[i:].split('\n'); out=[]
    for l in L:
        out.append(l); u=l.strip()
        if u.endswith(':') or not u or u.startswith(';'): continue
        if u=='RET' or u.startswith('JP (') or (_re.match(r'^(JP|JR)\s+[^,$]+$',u) and not u.startswith('JR $')): break
    blk='\n'.join(out)+'\n'
    return t[:i]+t[i+len(blk):],blk
def _hole(blks,n,lab_next):
    # blks: (text, exact size); n = hole size; fills the hole and asserts its end
    t=''; sz=0
    for b,k in blks: t+=b+';-\n'; sz+=k
    assert sz<=n,(sz,n)
    return t+(f'DS {n-sz},0\n' if n>sz else '')+f' ASSERT $=={lab_next}\n'
_hb={}
for _l in ('szm_go','LB5d_82C2','rzm_gg','szg_nk2','szo3','rzm1_rl2'):
    _tzt,_hb[_l]=_cutblk(_tzt,_l)
_szgv='szgok:\nDB 0\nszgnk:\nDB 0\nszgv:\nDB 0\nszgcf:\nDB 0\nszgk:\nDB 0\nszgO:\nDS 4\nszgN:\nDS 8\n'
assert _tzt.count(_szgv)==1; _tzt=_tzt.replace(_szgv,'')
assert _tzt.count('szck0:\nDW 0\nszck1:\nDW 0\n')==1; _tzt=_tzt.replace('szck0:\nDW 0\nszck1:\nDW 0\n','')
_i=_tzt.index('szyp:\n'); _j=_tzt.index('szcol:\nDS 512,0\n')
_pt=lambda x:str(int(bool(x&0x40) or (x&7)>=3))
_tb='szpt:\nDB '+','.join(_pt(x) for x in range(5))+'\n'
# (raster R4) szg's variables (17 bytes, read and written only by this block's code, absolute addresses) into the
# room sz1_left / sz1_ls left
_szck='szck0:\nDW 0\nszck1:\nDW 0\n'
_tb+=_hole([(_hb['szm_go'],33),(_szgv,17),(_szck,4),('szv_dl:\nDW 0x11F5\nszv_dr:\nDW 0x12B5\nszv_ix:\nDB 19\n',5)],0x3B,'szpt+0x40')
_tb+='DB '+_pt(0x40)+'\n'
_tb+=_hole([(_hb['LB5d_82C2']+_hb['rzm_gg'],30),(_hb['szg_nk2'],11),(_hb['szo3'],10),(_hb['rzm1_rl2'],7)],0x3F,'szpt+0x80')
_tb+='DB '+','.join(_pt(x) for x in range(0x80,0x85))+'\n;@SZH3\nDB '+_pt(0xC0)+'\n;@SZH4\n'
if _SZQ4:
    _tb+='szyp:\n'+''.join('DB '+','.join(f'HIGH(szqx)+{((16*r+i)>>3)&3}' for i in range(16))+'\n' for r in range(12))+';@SZH5\n'
    _tb+='szcol:\nDS 192,0\n;@SZH6\nDS 192,0\n'
    _tzt=_tzt[:_i]+_tb+_tzt[_j+len('szcol:\nDS 512,0\n'):]
    assert _tzt.index('szqx:')<_tzt.index('szpt:')<_tzt.index('szyp:')<_tzt.index('szcol:')
    XASSERT.append('HIGH(szpt)==HIGH(szqx)+4 && LOW(szpt)==0 && HIGH(szyp)==HIGH(szpt)+1 && HIGH(szcol)==HIGH(szyp)+1 && LOW(szcol)==0')
else:
    _tb+='szcol:\nDS 192,0\n;@SZH6\nDS 192,0\n;@SZH5\n'
    _tzt=_tzt[:_i]+_tb+_tzt[_j+len('szcol:\nDS 512,0\n'):]
    assert _tzt.index('szqx:')<_tzt.index('szpt:')<_tzt.index('szcol:') and 'szyp:' not in _tzt
    XASSERT.append('HIGH(szpt)==HIGH(szqx)+1 && LOW(szpt)==0 && HIGH(szcol)==HIGH(szpt)+1 && LOW(szcol)==0')
# (raster R4) no clip in the one-colour rows: every span R_NDISCL/R_NDISCR hold when r_dmb runs is inside CL..CR or
# empty (255, 0): f_discspans' rows are clipped by construction (fzfast only when cx-r >= CL and cx+r <= CR; fzslow's
# thresholds give L = CL once n >= cx-CL and R = CR once n >= CR-cx, rows empty below ET; fzsl_all, R_DISCROWS' and
# f_disc2's fills write 255 / 0), kept rows were built under the same window (fdk_chk's key holds CL..CB), and F_FRAME
# sets the window (2..253) before them.  sz1_d's clamps (sz_cl / sz_cl2 / sz_cr) never ran in the gate or any cov
# session; so sz1_c's and tzr's clip tests go, szm_lp jumps to sz1_cf / tzrf always (no RWS_FAST switch: the frame
# layer no longer publishes it) and sz1_d falls straight into sz1_f
for _o,_r in (('LD (sz_cl+1),A\nLD (sz_cl2+1),A\nLD (tzl_cl+1),A\n',''),
              ('LD (sz_cr+1),A\nLD (tzr_cr+1),A\nLD (tzl_cr+1),A\n',''),
              (f'''LD A,({RWS_FAST})
OR A
LD HL,sz1_c
JR Z,$+5
LD HL,sz1_cf
LD (szjc+1),HL
LD HL,tzr
JR Z,$+5
LD HL,tzrf
LD (szjr+1),HL
LD HL,0xFE7A
JR Z,$+5
LD HL,0x18+256*(sz1_f-sz1_d-2)
LD (sz1_d),HL
ASSERT sz1_f-sz1_d-2<128
''',''),
              ('szjc:\nJP NZ,sz1_c\n','JP NZ,sz1_cf\n'),
              ('szjr:\nJP tzr\n','JP tzrf\n'),
              ('''sz1_c:
tzl_cl:
CP 0
JR C,sz1_dt
LD H,(IX-0x60)
LD A,E
CP H
JR Z,tz_d2
tzl_cr:
LD A,0
CP E
JR C,sz1_dt
LD L,B
LD A,E
CP D
JR C,sz1_dt
LD A,H
JP tzl
NOP
NOP
NOP
NOP
tz_d2:
JP tzl_1
sz1_dt:
JP sz1_d
''',''),
              ('sz1_d:\nLD A,D\nsz_cl:\nCP 0\nJR NC,sz1_e\nsz_cl2:\nLD D,0\nsz1_e:\nsz_cr:\nLD A,0\nCP E\nJR NC,sz1_f\nLD E,A\nsz1_f:\n','sz1_d:\nsz1_f:\n'),
              ('tzr:\ntzr_cr:\nLD A,0\nCP E\nJR C,tzr_d\ntzrf:\n','tzrf:\n')):
    assert _tzt.count(_o)==1,_o
    _tzt=_tzt.replace(_o,_r)
for _l in ('sz_cl','sz_cr','tzl_cl','tzl_cr','tzr_cr','sz1_c:','sz1_dt','szjc','szjr','RWS','6399'):
    assert _l not in _tzt,_l
# tzrf's exits to sz1_d through tz_d1 (after tzr_b, in reach): one trampoline, not two
assert _tzt.count('tzr_d:\nJP sz1_d\n')==1 and _tzt.count('JR C,tzr_d\n')==2 and _tzt.count('tzr_d')==3
_tzt=_tzt.replace('tzr_d:\nJP sz1_d\n','').replace('JR C,tzr_d\n','JR C,tz_d1\n')
# (raster R4) tzl_1's two strips end in tzr's: the colour strip (x0 = D .. x1 = E) joins tzr's at its WL store
# (tzr_cm), the black one at tzr_b's (tzr_bm, LD E,H moved above it): one copy of each tail (+3 NOPs a tzl_1 row)
_a='''LD (IX-0x60),E
CP H
JR C,tzr_b
OR 3
LD B,0x1D
LD (BC),A
LD A,H
INC A
LD D,A
AND 0xFC
'''
assert _tzt.count(_a)==1; _tzt=_tzt.replace(_a,_a.replace('AND 0xFC','tzr_cm:\nAND 0xFC'))
_a='''tzr_b:
LD A,H
OR 3
LD B,0x1D
LD (BC),A
LD A,E
INC A
LD D,A
AND 0xFC
LD B,0x10
LD (BC),A
LD E,H
LD H,HIGH szyp
'''
assert _tzt.count(_a)==1
_tzt=_tzt.replace(_a,'''tzr_b:
LD A,H
OR 3
LD B,0x1D
LD (BC),A
LD A,E
INC A
LD E,H
tzr_bm:
LD D,A
AND 0xFC
LD B,0x10
LD (BC),A
LD H,HIGH szyp
''')
_i=_tzt.index('\ntzl_1:\n'); _j=_tzt.index('JP szkx\n',_i)+len('JP szkx\n')
_a=_tzt[_i:_j]
_b='''
tzl_1:
LD L,B
CP D
JP C,sz1_d
LD A,E
CP L
JP C,sz1_d
LD (IX+0x60),D
LD A,D
CP L
JR NC,tzl_b
LD A,L
DEC A
LD E,A
OR 3
LD B,0x1D
LD (BC),A
LD A,D
AND 0xFC
LD B,0x10
LD (BC),A
LD B,0x0E
'''
assert _a.startswith(_b) and _a.count('tzl_b:\nLD A,D\nDEC A\nLD E,A\nOR 3\nLD B,0x1D\nLD (BC),A\nLD A,L\nLD D,A\n')==1,_a
assert _tzt.count('tzl_b')==2
_tzt=_tzt[:_i]+'''
tzl_1:
LD L,B
CP D
JP C,sz1_d
LD A,E
CP L
JP C,sz1_d
LD (IX+0x60),D
LD A,D
CP L
JR NC,tzl_b
LD A,L
DEC A
LD E,A
OR 3
LD B,0x1D
LD (BC),A
LD A,D
JP tzr_cm
tzl_b:
DEC A
LD E,A
OR 3
LD B,0x1D
LD (BC),A
LD A,L
JP tzr_bm
'''+_tzt[_j:]
# (raster R4) tzl's black right-end tail (tzb_lb2) is tzh_ge's (tzb_lb): one copy, after tzh_ge (JR NC either way)
_a='tzb_lb2:\nDEC A\nLD E,A\nLD C,IYL\nPOP HL\nJP szkt_h\ntzh_ge:\n'
_b='tzb_lb:\nDEC A\nLD E,A\nLD A,IYL\nLD C,A\nPOP HL\nJP szkt_h\n'
assert _tzt.count(_a)==1 and _tzt.count(_b)==1 and _tzt.count('tzb_lb2')==2
_tzt=_tzt.replace(_a,'tzh_ge:\n').replace(_b,'tzb_lb:\nDEC A\nLD E,A\nLD C,IYL\nPOP HL\nJP szkt_h\n').replace('JR NC,tzb_lb2\n','JR NC,tzb_lb\n')
# (raster R4) szwx / szkx (a row's last strip) with two or more whole middle bytes: CALL szw_r / szk_r (the jump-in
# run, then the right edge) and the row exit, in place of their own copies of the run (128 bytes each) and edge:
# +8 NOPs a strip (CALL / RET), ~3.3 such strips of each kind an iteration
def _r4run(t,x,w):
    i=t.index(f'\n{x}_r:\n')+1; j=t.index(f'\n{x}_l:\n',i)+1
    e='LD A,IXL\nSUB 0xD4\nLD C,A\nINC IX\nJP szm_lp\n'
    k=t.index(e,j)+len(e)
    a=t[i:k]; b0=t.index(f'\n{w}_r:\n')+1; b1=t.index(f'\n{w}_l:\n',b0)+1; b2=t.index('RET\n',b1)+4
    assert a.replace(x,w).replace(e,'RET\n')==t[b0:b2],(a,t[b0:b2])
    return t[:i]+f'{x}_r:\nCALL {w}_r\n'+e+t[k:]
_tzt=_r4run(_r4run(_tzt,'szwx','szw'),'szkx','szk')
O('B5d',0x8242,0x8411,_tzt)
# (data role) szw_1 / szk_1's masks: page k of LB5_9E00 holds r_lm[x] AND r_rm[3-k]; page 0 is r_lm itself (asserted
# above), so r_lm is emitted here with pages 1..3 after it, and r_rm (B5 &9F00) the page before it: one 1280-byte fixed
# chunk (its users in several segments); the r_lm -> r_rm steps (INC B/H when r_rm followed r_lm) are DEC B/H
DROP('B5',0x9E00,0xA000)
XDATA.append((0x9D00,['LB5_9F00:']+['  DB '+','.join(str(_szrm(x)) for x in range(16*r,16*r+16)) for r in range(16)]+['LB5_9E00:']+['  DB '+','.join(str(_szlm(x)&_szrm(3-k)) for x in range(16*r,16*r+16)) for k in range(4) for r in range(16)],True))
XASSERT.append('HIGH(LB5_9F00)+1==HIGH(LB5_9E00) && LOW(LB5_9F00)==0')

# ---- r_drg natively with registers (tzdg; 21's rzg kept the r_ov variables in memory): E = row.  The old span
# (B'/C'), dirty extent (D'/E'), the intact piece (H'/L') in the shadow set, the new span in D/E and in r_nL/r_nR
# (r_segw and rzbmn read them), dcol in IYH, segs in IYL (IY saved: rzp's callers keep the row in IYL).  rzbmn / rzdw / r_segw as before.
def _tzb(ra,rb):
    # from the shadow context: rzbmn(C = shadow ra, E = shadow rb); returns in the main context
    return f'LD A,{ra}\nEXX\nLD C,A\nEXX\nLD A,{rb}\nEXX\nLD E,A\nCALL rzbmn\n'
_TZDG=f"""PUSH IY
LD A,E
LD (23),A
LD C,E
LD HL,0x00FF
LD ({_gwmn}),HL
XOR A
LD IYL,A
; (raster) the row's colours by parity from (14 + parity) and (&17F6 + parity), one copy (H = 0)
LD L,14
BIT 0,C
JR Z,$+3
INC L
LD A,(HL)
LD IYH,A
LD A,(LB5_AACB)
OR A
JR Z,tzdg_dn
LD A,(HL)
LD ({_gcA}),A
LD A,L
ADD A,0xF6-14
LD L,A
LD H,0x17
LD A,(HL)
LD ({_gcB}),A
LD H,0x0E
LD L,C
LD A,(HL)
{_bdn()}CP (HL)
JR NZ,tzdg_sg
ADD A,A
JR NZ,tzdg_sg
JR NC,tzdg_dn
LD A,({_gcB})
LD IYH,A
JR tzdg_dn
tzdg_sg:
LD IYL,1
tzdg_dn:
LD A,C
EXX
LD C,A
LD B,0
{_p16('0x11F5','0x14F5')}LD C,0xC0
LD D,(HL)
ADD HL,BC
LD E,(HL)
ADD HL,BC
LD A,(HL)
ADD HL,BC
LD B,(HL)
LD C,A
EXX
LD A,(10)
LD D,A
LD H,0x0F
LD L,C
LD A,(HL)
CP D
JR C,$+3
LD D,A
LD L,C
LD H,HIGH({_NDR})
LD A,(11)
CP (HL)
JR C,$+3
LD A,(HL)
LD E,A
CP D
JR NC,tzdg_n3
LD D,255
LD E,0
tzdg_n3:
LD A,D
LD ({_gnL}),A
LD A,E
LD ({_gnR}),A
EXX
LD A,C
CP B
JR C,tzi_e
LD A,E
CP D
JR C,tzi_w
CP B
JR C,tzi_w
LD A,C
CP D
JR C,tzi_w
LD A,D
SUB B
JR C,tzi_h0
LD H,A
LD A,C
SUB E
JR NC,$+3
XOR A
CP H
JR Z,tzi_l
JR C,tzi_l
LD A,E
JR tzi_hx
tzi_l:
LD A,H
OR A
JR Z,tzi_e
LD H,B
LD A,D
DEC A
LD L,A
JR tzi_x
tzi_w:
LD H,B
LD L,C
JR tzi_x
tzi_e:
LD HL,0xFF00
JR tzi_x
tzi_h0:
LD A,E
CP C
JR NC,tzi_e
tzi_hx:
INC A
LD H,A
LD L,C
tzi_x:
EXX
LD HL,LB5_AAC4
LD A,(HL)
LD (HL),0
LD H,A
LD A,IYL
OR A
JR Z,tzdg_dc0
LD A,H
OR A
JR Z,tzdg_wh
PUSH DE
EXX
LD A,D
EXX
CP D
JR C,$+3
LD D,A
LD A,D
LD ({_gnL}),A
EXX
LD A,E
EXX
CP E
JR NC,$+3
LD E,A
LD A,E
LD ({_gnR}),A
CALL LB5d_8784
POP DE
LD A,D
LD ({_gnL}),A
LD A,E
LD ({_gnR}),A
JR tzdg_nd
tzdg_wh:
CALL LB5d_8784
JR tzdg_nd
tzdg_dc0:
LD A,E
CP D
JR C,tzdg_nd
EXX
LD A,L
CP H
EXX
JR C,tzdg_full
EXX
LD A,L
EXX
CP D
JR C,tzdg_full
LD A,E
EXX
CP H
EXX
JR C,tzdg_full
LD A,D
EXX
CP H
LD A,H
EXX
JR NC,tzdg_d2
DEC A
LD C,D
LD E,A
LD A,IYH
LD D,A
CALL rzdw
tzdg_d2:
LD A,({_gnR})
LD E,A
EXX
LD A,L
EXX
CP E
JR NC,tzdg_nd
INC A
LD C,A
LD A,IYH
LD D,A
CALL rzdw
JR tzdg_nd
tzdg_full:
LD C,D
LD A,IYH
LD D,A
CALL rzdw
tzdg_nd:
EXX
LD A,C
CP B
JR C,tzb_oe
LD A,E
CP D
JR C,tzb_de
LD A,C
INC A
CP D
JR C,tzb_sep
LD A,E
INC A
CP B
JR C,tzb_sep
LD A,B
CP D
JR C,$+3
LD A,D
LD H,A
LD A,C
CP E
JR NC,$+3
LD A,E
LD L,A
{_tzb('H','L')}JR tzb_fin
tzb_sep:
{_tzb('D','E')}EXX
tzb_de:
{_tzb('B','C')}JR tzb_fin
tzb_oe:
LD A,E
CP D
EXX
JR C,tzb_fin
EXX
{_tzb('D','E')}tzb_fin:
LD A,(23)
LD C,A
LD B,0
{_nm()[:0]}{_nm()[:0]}LD HL,({_gnL})
LD (IX+0x60),L
LD (IX-0x60),H
{_p16('0x11F5','0x14F5')}LD (HL),255
{_p16('0x12B5','0x15B5')}LD (HL),0
LD E,C
LD D,0
LD A,(LB5_AACB)
OR A
CALL NZ,LB5_9639
tzb_nb:
LD A,({_gwmx})
LD L,C
LD H,0x1D
LD (HL),A
OR A
JR Z,tzb_nw
LD A,({_gwmn})
LD H,0x10
LD (HL),A
LD HL,LB5_99D6
LD A,C
CP (HL)
JR NC,$+3
LD (HL),A
INC L
CP (HL)
JR C,tzb_nw
LD (HL),A
tzb_nw:
POP IY
RET
"""
_i=_RZG.index('; rzbmn: black on')
# rzbmn / rzdw move into the r_dp2 unit (21's O B5d:88AF) in place of the unused rzs_a entry, so rzdw falls into rzs (no JP rzs)
_j=_RZG.index('LD A,(23)\nLD L,A\nJP rzs\n',_i)
assert _RZG[_j:]=='LD A,(23)\nLD L,A\nJP rzs\n' and _RZS.count('rzs_a:\nLD D,A\nLD A,(23)\nLD L,A\nrzs:\n')==1
O('B5d',0x88B2,0x8A02,'; zrl via zspan\n'+_RZ2+_RZS.replace('rzs_a:\nLD D,A\n',_RZG[_i:_j])+_dum('OB5d_88C3','OB5d_88C8'))
O('B5d',0x8A02,0x8C3F,'; zrl via zspan\n'+_TZDG+_dum('OB5d_8A4A','OB5d_8C0E','OB5d_8A50','OB5d_8C13','OB5d_8A3E','OB5d_8C03','OB5d_8A44','OB5d_8C09','OB5d_8A26'))

# ---- r_bstore: Y = row (keeps X, Y): BDN / BDX := NDN / NDX, the relaid-out r_bdx (see 21's _BDX).  The r_dbm
# patch still stores the BBC layout's high bytes into OB5_964A/9652/9658: dummies now.
rzslot('tzbs0+1','HIGH(LB5_9000+0x100)','HIGH(LB5_9000+0x400)')
rzslot('tzbs1+1','HIGH(LB5_9000+0x200)','HIGH(LB5_9000+0x500)')
rzslot('tzbs2+1','HIGH(LB5_9000)','HIGH(LB5_9300)')
O('B5',0x9639,0x9660,"""LD H,0x0E
LD L,E
LD A,(HL)
ADD A,A
CP 8
JR NC,tzbs_u
LD A,(HL)
OB5_9644:
LD H,HIGH(LB5_9000)
LD (HL),A
LD H,0x18
LD A,(HL)
tzbs0:
LD H,HIGH(LB5_9000+0x100)
LD (HL),A
LD H,0x19
LD A,(HL)
tzbs1:
LD H,HIGH(LB5_9000+0x200)
LD (HL),A
LD H,0x1A
LD L,(HL)
LD A,E
RLCA
RLCA
AND 3
tzbs2:
ADD A,HIGH(LB5_9000)
LD H,A
LD A,L
LD L,E
SET 7,L
SET 6,L
LD (HL),A
RET
tzbs_u:
OB5_965C:
LD H,HIGH(LB5_9000)
LD (HL),0x40
RET
"""+_dum('OB5_964A','OB5_9650','OB5_9656'))
# ---- cold per-buffer slots: the R_SETBUF-patched page operands in rarely run code (the dirty two-colour loop,
# r_dq, rzp, r_drg, szr, tzoe, szq3s, r_dla/r_dlb's head ...) read the page from a per-buffer variable instead (one
# R_SETBUF store per variable, not per site): LD HL,(szv_x0) / LD L,C for LD H,page / LD L,C; LD HL,szv_b+1 /
# ADD A,(HL) for ADD A,HIGH(r_bdx2 base); LD HL,(szv_dl/dr) for the r_dl / r_dr LD HL,nn; LD A,(szv_ix) for LD A,19.
_SZVCOLD=('rzm1_','LB5d_88B4','LB5d_8846','LB5d_8870','rzq','rzp','rzld','rzcrzx','rzf','szq3s','szr_','tzoe','tzdg','tzb_','rzl1_')
_szvn=[0]
def _szvconv(t):
    ls=t.split('\n'); out=[]; ctx=''; i=0
    while i<len(ls):
        l=ls[i]
        m=_re.match(r'^([A-Za-z_]\w*):$',l)
        if m and not _re.match(r'^(rzx\d+|OB5d?_[0-9A-F]{4})$',m[1]): ctx=m[1]
        cold=ctx.startswith(_SZVCOLD)
        if cold and m and _re.match(r'^(rzx\d+|rz2_ixh)$',m[1]) and i+2<len(ls):
            a,b=ls[i+1],ls[i+2]
            r=None
            if a=='LD H,HIGH(LB5_9000+0x100)' and b=='LD L,C': r=['LD HL,(szv_x0)','LD L,C']
            elif a=='LD H,HIGH(LB5_9000+0x200)' and b=='LD L,C': r=['LD HL,(szv_x1)','LD L,C']
            elif a=='ADD A,HIGH(LB5_9000)' and b=='LD H,A': r=['LD HL,szv_b+1','ADD A,(HL)','LD H,A']
            elif a=='DW 0x11F5' and out and out[-1]=='DB 0x21': out.pop(); r=['LD HL,(szv_dl)',b]
            elif a=='DW 0x12B5' and out and out[-1]=='DB 0x21': out.pop(); r=['LD HL,(szv_dr)',b]
            elif a=='LD A,19' and b=='ADC A,0': r=['LD A,(szv_ix)','ADC A,0']
            if r is not None:
                out+=r; i+=3; _szvn[0]+=1; continue
        out.append(l); i+=1
    return '\n'.join(out)
for _k,(_b,_t) in list(OV.items()):
    if _k[0] in ('B5d','B5') and ('rzx' in _t or 'rz2_ixh' in _t): OV[_k]=(_b,_szvconv(_t))
assert _szvn[0]>=16,_szvn[0]     # (21_raster2 rzldc: one copy of _ldc, not four; rzf and szq3s gone)
_k=('B5d',0x8242); OV[_k]=(OV[_k][0],OV[_k][1]+'\nszv_x0:\nDB 0,HIGH(LB5_9000+0x100)\nszv_x1:\nDB 0,HIGH(LB5_9000+0x200)\nszv_b:\nDB 0,HIGH(LB5_9000)\n')   # (raster R4: szv_dl / dr / ix in hole 1; these three stay here: R_SETBUF's slot list, below, keeps only labels defined by now)
rzslot('szv_x0+1','HIGH(LB5_9000+0x100)','HIGH(LB5_9000+0x400)')
rzslot('szv_x1+1','HIGH(LB5_9000+0x200)','HIGH(LB5_9000+0x500)')
rzslot('szv_b+1','HIGH(LB5_9000)','HIGH(LB5_9300)')
rzslot('szv_dl+1','0x11','0x14')
rzslot('szv_dr+1','0x12','0x15')
rzslot('szv_ix',19,22)
# (raster R4) more R_SETBUF slots read from the per-buffer variables: sites run n < ~1.1 times an iteration, where
# the slot's store in R_SETBUF (4 NOPs, 3 bytes, every iteration) costs more than the site's extra NOPs (3n or 4n)
_szv4=[('LD L,C\nrzx13:\nLD H,HIGH(LB5_9000)\nLD (HL),A\n','LD HL,(szv_b)\nLD L,C\nLD (HL),A\n'),
 ('LD L,C\nrzx6:\nLD H,HIGH(LB5_9000)\nCP (HL)\n','LD HL,(szv_b)\nLD L,C\nCP (HL)\n'),
 ('LD L,C\nrzx56:\nLD H,HIGH(LB5_9000)\nLD (HL),E\n','LD HL,(szv_b)\nLD L,C\nLD (HL),E\n'),
 ('rzx58:\nLD H,HIGH(LB5_9000)\nCP (HL)\n','LD HL,(szv_b)\nLD L,C\nCP (HL)\n'),
 ('rzx30:\nLD H,HIGH(LB5_9000+0x200)\nCP (HL)\n','LD HL,(szv_x1)\nLD L,C\nCP (HL)\n'),
 ('rzx31:\nADD A,HIGH(LB5_9000)\nLD H,A\n','LD HL,szv_b+1\nADD A,(HL)\nLD H,A\n'),
 ('rzx37:\nADD A,HIGH(LB5_9000)\nLD H,A\n','LD HL,szv_b+1\nADD A,(HL)\nLD H,A\n'),
 ('rzx48:\nADD A,HIGH(LB5_9000)\nLD H,A\n','LD HL,szv_b+1\nADD A,(HL)\nLD H,A\n'),
 ('rzx51:\nADD A,HIGH(LB5_9000)\nLD H,A\n','LD HL,szv_b+1\nADD A,(HL)\nLD H,A\n'),
 ('rzm_ixh:\nLD A,19\nADC A,0\n','LD A,(szv_ix)\nADC A,0\n'),
 ('LD L,C\nrzx12:\nLD H,HIGH(LB5_9000)\nLD D,(HL)\n','LD HL,(szv_b)\nLD L,C\nLD D,(HL)\n'),
 ('rzx7:\nLD H,HIGH(LB5_9000+0x100)\nCP (HL)\n','LD HL,(szv_x0)\nLD L,C\nCP (HL)\n'),
 ('rzx8:\nLD H,HIGH(LB5_9000+0x200)\nCP (HL)\n','LD HL,(szv_x1)\nLD L,C\nCP (HL)\n'),
 ('tzbs0:\nLD H,HIGH(LB5_9000+0x100)\nLD (HL),A\n','LD HL,(szv_x0)\nLD L,E\nLD (HL),A\n'),
 ('tzbs1:\nLD H,HIGH(LB5_9000+0x200)\nLD (HL),A\n','LD HL,(szv_x1)\nLD L,E\nLD (HL),A\n')]   # (tzbs2 keeps its slot: L is live there)
for _o,_r in _szv4:
    _n=0
    for _k,(_b,_t) in list(OV.items()):
        if _k[0] in ('B5d','B5') and _o in _t:
            _n+=_t.count(_o); OV[_k]=(_b,_t.replace(_o,_r))
    assert _n==1,(_o,_n)
# ---- R_SETBUF again: drop the slots whose code was replaced above, then re-emit (keep last)
_szdef=set()
for (_m,_a),(_b,_t) in OV.items():
    for _l in _re.findall(r'^\s*([A-Za-z_][A-Za-z0-9_]*):',_t,_re.M): _szdef.add(_l)
rzbuf[:]=[e for e in rzbuf if e[0].split('+')[0] in _szdef]
# placeholder words (_dum) for operands of replaced code: R_SETBUF need not patch them
_szdummy=set()
for (_m,_a),(_b,_t) in OV.items():
    _ls=_t.split('\n'); _run=[]
    for _x in _ls:
        _x=_x.strip()
        if _re.match(r'^[A-Za-z_][A-Za-z0-9_]*:$',_x): _run.append(_x[:-1])
        else:
            if _x=='DW 0': _szdummy.update(_run)
            _run=[]
def _szpatch(mp,a0,a1,keep=lambda m,a:True):
    t=[];cur=None;pend=[]
    def flush():
        if pend:
            t.append(f'LD HL,LB5_{cur:04X}\nADD HL,BC\nLD A,(HL)'); t.extend(pend)
    for it in P.items:
        if it.map!=mp or not a0<=it.addr<a1 or it.kind!='I': continue
        if it.op=='LDA':
            flush(); cur=it.val; pend=[]
        elif it.op=='STA':
            a=it.val-2; m='B5d' if a<0x9000 else 'B5'
            if (m,a) in _DEAD or it.val==0x99C9: continue
            smc_targets[(m,a)]=at[m][a]
            if f'O{m}_{a:04X}' in _szdummy: continue
            if not keep(m,a): continue
            pend.append(f'LD (O{m}_{a:04X}+1),A')
    flush()
    return '\n'.join(t)+'\n'
def _szsetbuf():
    for n,v0,v1 in rzbuf:
        if isinstance(v0,int): assert v1-v0==3,(n,v0,v1)
    # (size) every slot's buffer-1 value is its buffer-0 value + 3 (asserted at assembly): one run of stores for
    # both buffers, A = v + 3 * buffer, the groups stepped by ADD A,(difference) (was a run per buffer, 153 bytes each)
    g={}
    for e in rzbuf: g.setdefault(str(e[1]),[]).append(e)
    t='LD A,C\nADD A,A\nADD A,C\n'; prev=None
    for i in range(0,len(rzbuf),8): t+='ASSERT '+' && '.join(f'((({e[2]})-({e[1]}))&255)==3' for e in rzbuf[i:i+8])+'\n'
    for v,es in g.items():
        t+=(f'ADD A,{v}\n' if prev is None else f'ADD A,(({v})-({prev}))&255\n')+''.join(f'LD ({e[0]}),A\n' for e in es)
        prev=v
    return ('AND 1\nLD HL,LB5_99C9\nCP (HL)\nRET Z\nLD (HL),A\nLD C,A\n'+_szpatch('B5',0x9668,0x975F,_szd2no)+
            t+'RET\n')
# R_DISC2's own operands (B5:BABB-BD40: r_s2l/r_s2r and the layer's r_sl/r_sr) are patched by R_DISC2 itself when
# the buffer differs from the one they were last patched for (szd2_b), not by R_SETBUF: R_DISC2 is rare, and from
# R_SETBUF's segment every one of those stores was a cross-segment zfw call.  The stores go through HL (LD HL,slot
# is a reference, which kzpart binds: R_DISC2's head and its patched code share a segment, no code-store thunk).
_szd2no=lambda m,a: not (m=='B5' and (0xBABB<=a<0xBD40 or a in (0xAFEE,0xAFF6,0xB2C2,0xB2C7,0xB2CC,0xB2D1,0xB5C5,0xB5CD,0xB5D7,0xB5DC)))
_szd2=lambda m,a: m=='B5' and 0xBABB<=a<0xBD40
O('B5',0xBABB,0xBABE,'''LD A,(LB5_99C9)
LD HL,szd2_b
CP (HL)
JP Z,szd2_ok
LD (HL),A
LD C,A
'''+_re.sub(r'LD \((OB5_[0-9A-F]{4}\+1)\),A',r'LD HL,\1\nLD (HL),A',_szpatch('B5',0x9668,0x975F,_szd2))+'''szd2_ok:
LD A,(LB5_99C9)
LD C,A
JP LB5_BABE
szd2_b:
DB 0xFF
''')
O('B5',0x9660,0x9762,_szsetbuf())
# r_dbm's boundary-array operand patching: only the operands that are still real code
O('B5d',0x815B,0x81CD,_szpatch('B5d',0x815B,0x81BA))
# R_DISCROWS lo/hi merge + buffer reset (B5d:803B-80A1): the R_PR* block (99AF..99C4, one page) walked with L,
# DYT/DYB/NT held in D/B instead of LD HL,nn/ADD HL,BC per access; B,D back to 0 before every exit/call
for _a in (0x99CA,0x99D0,0x99DA,0x99DB,0x99DC,0x99C2,0x99DF): refs['B5'].add(_a)
O('B5d',0x8054,0x80BA,'''ASSERT HIGH(LB5_99CA)==HIGH(LB5_99DF)
ASSERT LB5_99DF-LB5_99CA==0x15
LD HL,LB5_99CA
ADD HL,BC
LD D,(HL)
INC L
INC L
LD B,(HL)
CP D
JR C,dsc5_a
LD A,D
dsc5_a:
LD L,LOW(LB5_99DA)
CP (HL)
JR C,dsc5_b
LD A,(HL)
dsc5_b:
INC L
INC L
LD (HL),A
INC L
INC L
LD (HL),D
INC L
LD (HL),B
LD A,C
ADD A,LOW(LB5_99D0)
LD L,A
LD A,(HL)
CP B
JR NC,dsc5_c
LD A,B
dsc5_c:
LD L,LOW(LB5_99DB)
CP (HL)
JR NC,dsc5_d
LD A,(HL)
dsc5_d:
INC L
INC L
LD (HL),A
LD B,0
LD D,B
CALL @FLB5_B7C0@
LD HL,LB5_99CA
ADD HL,BC
LD (HL),255
INC L
INC L
LD (HL),B
INC L
INC L
LD A,(LB5_99DA)
LD (HL),A
LD D,A
INC L
INC L
LD A,(LB5_99DB)
LD (HL),A
LD A,(LB5_99DD)
LD L,LOW(LB5_99DC)
CP (HL)
JR NC,dsc5_go
LD D,B
CALL @FLB5d_8137@
RET
dsc5_go:
INC A
LD (32),A
CP D
JR C,dsc5_k
LD A,D
dsc5_k:
LD D,B
''')
# r_dbm tail (B5d:81CF-821F): set PRBMODE/r_bon, then zero R_NDN over lo..min(nt-1,hi) and nb+1..hi
# (or lo..hi when R_NDF=0); zr inlined twice as DJNZ fills, SMC zre slot dropped
for _a in (0x99D8,0x99DA,0x99DB,0x99DC,0x99C2,0xAACB): refs['B5'].add(_a)
O('B5d',0x81E2,0x8232,'''LD A,(0x17F5)
LD HL,LB5_99D8
ADD HL,BC
LD (HL),A
LD HL,LB5_AACB
LD (HL),1
OR A
LD A,(LB5_99DC)
LD C,A
JR Z,zr81_tail
LD A,(LB5_99DA)
OR A
JR Z,zr81_nb
DEC A
LD HL,LB5_99DD
CP (HL)
JR C,zr81_a
LD A,(HL)
zr81_a:
SUB C
JR C,zr81_nb
INC A
LD B,A
LD H,14
LD L,C
XOR A
zr81_l1:
LD (HL),A
INC L
DJNZ zr81_l1
zr81_nb:
LD A,(LB5_99DB)
INC A
LD C,A
zr81_tail:
LD A,(LB5_99DD)
SUB C
JR C,zr81_end
INC A
LD B,A
LD H,14
LD L,C
XOR A
zr81_l2:
LD (HL),A
INC L
DJNZ zr81_l2
zr81_end:
''')
# disc-window fill (B5d:809F-80E2): R_NDISCL[x]=FF / R_NDISCR[x]=0 over lo..lim-1 and max(nb+1,lo)..T0-1
# as two DJNZ passes (R_NDISCR+x with INC HL, 0F00+x with INC L); local pe1/pe2 SMC slots dropped (only read here)
O('B5d',0x80B8,0x80FB,'''LD A,(32)
LB5d_80BA:
LD HL,LB5_99DC
LD C,(HL)
SUB C
JR Z,pd80_b
JR C,pd80_b
LD H,HIGH(LB7_BF00)
LD L,C
LD B,A
LD D,A
XOR A
pd80_z1:
LD (HL),A
INC HL
DJNZ pd80_z1
LD B,D
LD D,A
LD H,15
LD L,C
DEC A
pd80_f1:
LD (HL),A
INC L
DJNZ pd80_f1
pd80_b:
LD A,(LB5_99DA)
INC A
JR Z,pd80_end
LD A,(LB5_99DB)
INC A
LD HL,LB5_99DC
CP (HL)
JR NC,pd80_c
LD A,(HL)
pd80_c:
LD C,A
LD HL,32
CP (HL)
JR NC,pd80_end
LD A,(HL)
SUB C
LD H,HIGH(LB7_BF00)
LD L,C
LD B,A
LD D,A
XOR A
pd80_z2:
LD (HL),A
INC HL
DJNZ pd80_z2
LD B,D
LD D,A
LD H,15
LD L,C
DEC A
pd80_f2:
LD (HL),A
INC L
DJNZ pd80_f2
pd80_end:
''')
import os as _os
# (data role) the rest of the table block's holes (markers ;@SZH3..6, left above) take routines of later overrides of the
# same raster code: szpt &85..&BF and &C1..&FF, szyp rows 192..255, szcol page 0 rows 192..255 (moved whole, as above)
def _ovcut(k,labs):
    b,t=OV[k]; out=''
    for l in labs:
        t,x=_cutblk(t,l); out+=x
    OV[k]=(b,t); return out
_K0=('B5d',0x8242)
_hz={'rzcol':(_ovcut(('B5d',0x8507),('rzcol','rzcol3','rzcol1','rzcol4')),57),
     'rze0':(_ovcut(('B5d',0x8507),('rze0','rze0_l')),54),
     'szcol_f':(_ovcut(_K0,('szcol_f',)),9),
     'rzput':(_ovcut(('B5d',0x8507),('rzput',)),17),
     'rzp_rp':(_ovcut(('B5d',0x8507),('rzp_rp',)),4),
     'rzp_nq':(_ovcut(('B5d',0x8507),('rzp_nq',)),7),
     'rzq_g':(_ovcut(('B5d',0x8507),('rzq_g',)),48),
     'rz2_pw':(_ovcut(('B5d',0x88B2),('rz2_pw',)),15)}
# (raster R8) rz2_on (0.02/iter, JP C only) into hole 5's room (zrow1's edge code left it): its JR back as a JP
_hz['rz2_on']=(_ovcut(('B5d',0x88B2),('rz2_on',)),17)
assert _hz['rz2_on'][0].count('JR rz2_nw\n')==1; _hz['rz2_on']=(_hz['rz2_on'][0].replace('JR rz2_nw\n','JP rz2_nw\n'),18)
_b0,_t0=OV[_K0]
# (raster R4) szr's variables (9 bytes), rzp's counts and colours (rzok, rznk, rzc0, rzc1: two words) and zrow1's (3)
# into hole 5's spare room (absolute addresses only; not R_SETBUF slots, whose labels must be defined before its list)
_szrv='szr_nd:\nDB 0\nszr_nl:\nDB 0\nszr_nr:\nDB 0\nszr_ol:\nDB 0\nszr_or:\nDB 0\nszr_b:\nDB 0,0,0,0\n'
assert _t0.count(_szrv)==1; _t0=_t0.replace(_szrv,'')
_rzv='rzok:\nDB 0\nrznk:\nDB 0\nrzc0:\nDB 0\nrzc1:\nDB 0\n'
_b1,_t1=OV[('B5d',0x8507)]; assert _t1.count(_rzv)==1; OV[('B5d',0x8507)]=(_b1,_t1.replace(_rzv,''))
_hz['szrv']=(_szrv,9); _hz['rzv']=(_rzv,4)
_zr1v='zr1_r:\nDB 0\n'
_b1,_t1=OV[('B5d',0x8DE5)]; assert _t1.count(_zr1v)==1; OV[('B5d',0x8DE5)]=(_b1,_t1.replace(_zr1v,''))
_hz['zr1v']=(_zr1v,1)
# szcae / szcao (4-aligned: tz2s indexes them by a 2-bit sum) into hole 5's spare room at a multiple of 4
_szc='ALIGN 4\nszcae:\nDB 0,0\nszcao:\nDB 0,0\n'
assert _t0.count(_szc)==1; _t0=_t0.replace(_szc,'')
_hz['szcae']=('szcae:\nDB 0,0\nszcao:\nDB 0,0\n',4)   # (raster R8) first in hole 5 (4-aligned there)
for _mk,_bl,_n,_nx in ((';@SZH3',('rzcol',),59,'szpt+0xC0'),(';@SZH4',('rze0','szcol_f'),63,'szpt+0x100'),
                       (';@SZH5',('szcae','rzput','rzp_rp','szrv','rzv','zr1v','rzp_nq','rz2_on'),64,'szyp+0x100'),(';@SZH6',('rzq_g','rz2_pw'),64,'szcol+0x100')):
    assert _t0.count(_mk+'\n')==1,_mk
    if _mk==';@SZH5' and not _SZQ4:   # (wr9) no szyp page: hole 5's blocks follow szcol's second page as plain code (szcae first, 4-aligned there)
        _t0=_t0.replace(_mk+'\n',''.join(_hz[x][0]+';-\n' for x in _bl)+' ASSERT (szcae&3)==0\n'); continue
    _t0=_t0.replace(_mk+'\n',_hole([_hz[x] for x in _bl],_n,_nx))
OV[_K0]=(_b0,_t0)
# (raster R4) rzs (the disc window's span core) ends in szw's jump-in run: both patch a JR at 128 - 2k (k = whole
# bytes after the first) with the run's end 126 bytes on and the same right edge (B = r_rm's page, C = E, RET), so
# rzs patches szw_j and jumps to szw_lw (its last LD (HL),A / INC L) in place of its own run (62 pairs) and edge:
# +3 NOPs a call (JP), ~3.3 calls an iteration
_k=('B5d',0x88B2); _b,_t=OV[_k]
_a='LD (HL),A\nINC L\nrzs_j:\nJR $\nDW 0\n'+'LD (HL),D\nINC L\n'*62+'\nDEC B\nLD C,E\nLD A,(BC)\nLD B,A\nLD A,D\nXOR (HL)\nAND B\nXOR (HL)\nLD (HL),A\nRET\n'
assert _t.count(_a)==1 and _t.count('LD (rzs_j+1),A\n')==1 and _t.count('rzs_j')==2
OV[_k]=(_b,_t.replace(_a,'JP szw_lw\n').replace('LD (rzs_j+1),A\n','LD (szw_j+1),A\n'))
_b,_t=OV[_K0]
_a='XOR (HL)\nLD (HL),A\nINC L\nszw_j:\nJR $\n'+'LD (HL),D\nINC L\n'*63+'szw_l:\nLD B,HIGH(LB5_9F00)\nLD C,E\n'
assert _t.count(_a)==1,_t.count(_a)
OV[_K0]=(_b,_t.replace(_a,_a.replace('LD (HL),A\nINC L\nszw_j:','szw_lw:\nLD (HL),A\nINC L\nszw_j:')))
# (raster R4) dummy operand words (_dum: labels + DW 0) for replaced code that nothing reads or writes any more
# (no reference left in the linked code): dropped (an undefined label would fail the assembly if one were used)
_r4dead=['OB5d_8000','OB5d_8A4A','OB5d_8C0E','OB5d_8A50','OB5d_8C13','OB5d_8A3E','OB5d_8C03','OB5d_8A44','OB5d_8C09','OB5d_8A26',
 'OB5_964A','OB5_9650','OB5_9656','OB5d_88C3','OB5d_88C8','OB5d_8D79','OB5d_8E05','OB5d_8E0F','OB5d_8E1C','OB5d_8E21','OB5d_8854','OB5d_885C','OB5d_8878','OB5d_8881','OB5d_8889','OB5d_889E']+_RZOLD
for _k,(_b,_t) in list(OV.items()):
    if _k[0] not in ('B5','B5d'): continue
    _ls=_t.split('\n'); _o=[]; _i=0
    while _i<len(_ls):
        _j=_i
        while _j<len(_ls) and _ls[_j].strip().endswith(':') and _ls[_j].strip()[:-1] in _r4dead: _j+=1
        if _j>_i and _j<len(_ls) and _ls[_j].strip()=='DW 0': _i=_j+1; continue
        _o.append(_ls[_i]); _i+=1
    OV[_k]=(_b,'\n'.join(_o))
# (raster R4) rz2 (r_dp2's general one-colour row: rzp's one-colour rows, r_dla / r_dlb) reads the same R_NDISCL /
# R_NDISCR, always inside CL..CR (see the szm loop above; its clamps never ran either): no clamp, no CL / CR patching
_n=0
for _k,(_b,_t) in list(OV.items()):
    if _k[0]!='B5d': continue
    _o='rz2:\nLD IYL,C\nrz2_cl:\nLD D,0\nLD B,0x0F\nLD A,(BC)\nCP D\nJR C,rz2_a\nLD D,A\nrz2_a:\nLD L,C\nLD H,HIGH(LB7_BF00)\nrz2_cr:\nLD A,0\nCP (HL)\nJR C,rz2_b\nLD A,(HL)\nrz2_b:\n'
    _n+=_t.count(_o)*100
    _t=_t.replace(_o,'rz2:\nLD IYL,C\nLD B,0x0F\nLD A,(BC)\nLD D,A\nLD L,C\nLD H,HIGH(LB7_BF00)\nLD A,(HL)\n')
    for _o in ('LD A,(10)\nLD (rz2_cl+1),A\nLD A,(11)\nLD (rz2_cr+1),A\n','LD A,(10)\nLD (rz2_cl+1),A\n','LD A,(11)\nLD (rz2_cr+1),A\n'):
        _n+=_t.count(_o); _t=_t.replace(_o,'')
    OV[_k]=(_b,_t)
assert _n==103,_n
# the same for szr's and tzdg's (r_drg's) clamps of the new span
_n=0
for _k,(_b,_t) in list(OV.items()):
    if _k[0]!='B5d': continue
    for _o,_r in (('LD D,A\nLD A,(10)\nCP D\nJR C,$+3\nLD D,A\nLD L,C\nLD H,HIGH(LB7_BF00)\nLD E,(HL)\nLD A,(11)\nCP E\nJR NC,$+3\nLD E,A\nLD A,E\n',
                   'LD D,A\nLD L,C\nLD H,HIGH(LB7_BF00)\nLD E,(HL)\nLD A,E\n'),
                  ('LD A,(10)\nLD D,A\nLD H,0x0F\nLD L,C\nLD A,(HL)\nCP D\nJR C,$+3\nLD D,A\nLD L,C\nLD H,HIGH(LB7_BF00)\nLD A,(11)\nCP (HL)\nJR C,$+3\nLD A,(HL)\nLD E,A\n',
                   'LD H,0x0F\nLD L,C\nLD D,(HL)\nLD H,HIGH(LB7_BF00)\nLD A,(HL)\nLD E,A\n')):
        _n+=_t.count(_o); _t=_t.replace(_o,_r)
    OV[_k]=(_b,_t)
assert _n==2,_n
if _os.environ.get('SZDUMP'):
    with open(_os.environ['SZDUMP'],'w') as _f:
        for (_m,_a),(_b,_t) in OV.items():
            _f.write(f'@ {_m} {_a:04X} {_b:04X}\n')
            for _l in _re.findall(r'^\s*([A-Za-z_][A-Za-z0-9_]*):',_t,_re.M): _f.write(_l+'\n')
# (raster R5) szq's A copies (no strip yet) share their cold strips' bodies with B: A's strip at node j >= 2 is
# B's matching strip plus the WL store (LD H,A at w<j>'s head; LD H,N<j> for m<j> / l<c+1>, whose LD A,N<j> :
# LD H,A comes after a few instructions that touch neither; c = 3 keeps WL in szwl3: LD (szwl3),A, and for m / l
# EX AF,AF' around LD A,N<j> : LD (szwl3),A), then JP into B's body, which ends where A's did (B's n<j>, or
# szq_wr).  Checked here: A's body less the WL store is B's, instruction for instruction.  The j = 1 strips stay
# (~7 a frame: +3 NOPs each), but for szq3c's w1 (0.5 a frame); the j >= 2 ones run ~0.5 a frame.
def _r5szq(t):
    L=t.split('\n'); n=0
    def blk(lab):
        i=L.index(lab+':'); j=i+1; out=[]
        while True:
            s=L[j]
            if s.endswith(':'): out.append(('lab',s[:-1])); j+=1; continue
            out.append(('ins',s)); j+=1
            if s.startswith(('JP ','JR ')) and ',' not in s: break
        return i,j,out
    for c in (1,2,3):
        p=f'szq{c}c'; q=p+'B'; NN=['B','C','D','E','H']
        for jj in range(1 if c==3 else 2,c+2):
            for kind in (('w',) if jj==1 else ('w','m')):
                lab=f'{p}_{kind}{jj}' if not (kind=='m' and jj==c+1) else f'{p}_l{jj}'
                blab=q+lab[len(p):]
                i,j,a=blk(lab); bi,bj,b=blk(blab)
                ai=[s for k,s in a if k=='ins']; bins=[s for k,s in b if k=='ins']
                # B's end: JR q_n<j> where A has JP q_n<j>, or B falls into q_n<j> (blk ran on past it)
                labs=[s for k,s in b if k=='lab']
                if labs:
                    assert labs[0]==f'{q}_n{jj}',(blab,labs); bins=bins[:[x for x in range(len(b)) if b[x]==('lab',labs[0])][0]]
                    bins=[s for k,s in b[:b.index(('lab',labs[0]))] if k=='ins']
                    bins.append(f'JP {q}_n{jj}')
                else:
                    if bins[-1]==f'JR {q}_n{jj}': bins[-1]=f'JP {q}_n{jj}'
                assert all(k=='ins' for k,s in a),lab
                wl='LD H,A' if c<3 else 'LD (szwl3),A'
                kw=ai.index(wl); assert ai[:kw]+ai[kw+1:]==bins,(lab,ai,bins)
                if kind=='w':
                    assert all(s in ('EXX','LD C,A') for s in ai[:kw]),ai[:kw]
                    new=[wl,f'JP {blab}']
                else:
                    Nj=NN[jj]
                    k0=ai.index(f'LD A,{Nj}')
                    assert k0<kw and all(s in ('EXX','LD C,A') for s in ai[k0+1:kw]),ai
                    assert not any(('H' in s.split(' ',1)[1]) or s.startswith(('EX','CALL','PUSH','POP')) for s in ai[:k0] if ' ' in s),ai[:k0]
                    new=[f'LD H,{Nj}',f'JP {blab}'] if c<3 else ["EX AF,AF'",f'LD A,{Nj}','LD (szwl3),A',"EX AF,AF'",f'JP {blab}']
                L[i+1:j]=new; n+=1
    assert n==13,n
    return '\n'.join(L)
_b,_t=OV[_K0]; OV[_K0]=(_b,_r5szq(_t))
# (raster R5) the boundaries szq's chains see are ordered: PC_ROWS (30_planet) inserts a crossing x only when
# L < x <= R (x <= L flips the colour, x > R is dropped; zrb's pair the same: E > L, E + 2D - 1 < R) in order, and
# szg's lists for a changed count are padded with R + 1 (old: the stored R + 1) or shifted down onto L (szg_k1 /
# szg3_vo / szg_k12), so old and new lists are both non-decreasing.  In A (no strip yet) node j's old boundary is
# then >= N(j-1): node j-1 drew nothing, so O(j-1) = N(j-1), or O(j-1) > N(j-1) = N(j) (its k path; node 0's
# black strip always draws), and O(j) >= O(j-1).  A's f<j> tests (old boundary left of the previous new one) never
# take: gone.  (The k paths' equal test stays: szg's padding makes N(c+1) = N(c), its shift N1 = N0.)
def _r5szf(t):
    n=0; NN=['B','C','D','E','H']
    for c in (1,2,3):
        p=f'szq{c}c'
        for j in range(1,c+2):
            o=f'CP {NN[j-1]}\nJR C,{p}_f{j}\n'; assert t.count(o)==1,(o,t.count(o)); t=t.replace(o,'')
            o=f'\n{p}_f{j}:\nLD A,{NN[j-1]}\nCP {NN[j]}\nJR C,{p}_w{j}\nJR {p}_n{j}\n'; assert t.count(o)==1,o; t=t.replace(o,'\n')
            assert f'{p}_f{j}\n' not in t and f'{p}_f{j}:' not in t; n+=1
    assert n==9,n
    return t
_b,_t=OV[_K0]; OV[_K0]=(_b,_r5szf(_t))
# (wr9, bank-7 bytes) szqx as one page (x>>2) and no szyp: szw's row base operand holds the real row base (zrl/zrh),
# the strip's first byte is HIGH(szqx)[x] OR the base's low byte (+2 NOPs a strip, ~98 strips/iter); the row base
# loads read zrl directly (LD H,HIGH zrl ... INC H: -1 NOP each, ~55/iter); the szwx/szkx tails OR (HL) (+1 NOP).
# -768 bytes of szqx pages 1-3 and the 192-byte szyp table (Grind5's speed tables, kept out of bank 7 now)
def _wr9_szq(t):
    n=t.count('LD H,HIGH szyp\n'); assert n==t.count('LD H,HIGH(zrl)+1\n')==15,(n,t.count('LD H,HIGH(zrl)+1\n'))
    # every szyp load reaches its LD H,HIGH(zrl)+1 with L = row and H untouched: check, then rewrite
    for m in _re.finditer(r'LD H,HIGH szyp\n((?:[^\n]*\n)*?)LD H,HIGH\(zrl\)\+1\n',t):
        for x in m[1].split('\n')[:-1]:
            assert x in ('LD L,C','LD A,(HL)','LD B,(HL)','LD C,D','LD C,A','LD D,B','LD D,A'),(x,m[0])
    t=t.replace('LD H,HIGH szyp\n','LD H,HIGH zrl\n').replace('LD H,HIGH(zrl)+1\n','INC H\n')
    o='LD B,(HL)\nINC H\nLD H,(HL)\nLD A,(BC)\nLD L,A\nJP sz'
    n=t.count(o); assert n==4,n
    t=t.replace(o,'LD B,HIGH(szqx)\nLD A,(BC)\nOR (HL)\nINC H\nLD H,(HL)\nLD L,A\nJP sz')
    assert 'LD B,(HL)\nINC H' not in t
    for h in ('szw_h','szk_h','szwt_h','szkt_h'):
        o=f'{h}:\nLD B,L\nLD A,(BC)\nLD L,A\n'; assert t.count(o)==1,h
        t=t.replace(o,f'{h}:\nLD B,HIGH(szqx)\nLD A,(BC)\nOR L\nLD L,A\n')
    assert 'szyp' not in t
    return t
if not _SZQ4:
    _b,_t=OV[_K0]; OV[_K0]=(_b,_wr9_szq(_t))
    for _k,(_b,_t) in OV.items(): assert 'szyp' not in _t and 'HIGH(zrl)+1' not in _t,_k
# (wr9) zsw_px (7 bytes, the stars' clipped-pixel mask) was the stars text's last routine: under PIECEMIN its RET could
# not end a piece, so R_DISC2 (65_gB6B5's B5 BABB, cold, no screen access of its own) fell into the stars' unit and
# would sit in bank 7 with them.  It goes after stw_cnew's JP stw_b instead; the stars text now ends at zsw_b2's RET.
_k=('B5',0xB800); _b,_t=OV[_k]
_a='zsw_px:\nLD B,HIGH(LB5_9E00)\nLD A,(BC)\nLD H,A\nDEC B\nLD A,(BC)\nAND H\nRET\n'
assert _t.count(_a)==1 and _t.rstrip().endswith(_a.rstrip()),_t[-200:]
_t=_t.replace(_a,'')
assert _t.count('JP stw_b\n')==1
OV[_k]=(_b,_t.replace('JP stw_b\n','JP stw_b\n'+_a))
# ---- (parity, disc) the old-span arrays page-aligned: R_DISCL (this buffer's rows' old left ends; it was &1435 /
# &1735) and R_DISCR (old right ends; &1375 / &1675) are four page-aligned 192-byte fixed chunks (szsl0 / szsl1,
# 255s; szsr0 / szsr1, 0s: their starting contents, which the BBC's image held at the old addresses), so an entry is
# page:row and no pointer has to follow the row: IX was R_DISCR + &60 + row with (IX-&60) / (IX+&60) the two
# entries and an INC IX every row (3 NOPs x 66.6 rows/iter).  Now
#   IXH = this buffer's R_DISCR page for the whole of r_dmb / r_dla (set from R_CUR at their heads);
#   IXL = the row, set (LD IXL,C) only by the paths that need it: (IX+0) = R_DISCR[row] where the row is in no
#         register (szq's chains after a strip), and the row itself after a strip (LD C,IXL: it was IXL - &D5;
#         szq's own copy of the row, szqrow, is gone);
#   R_DISCL through its page: patched by R_SETBUF in the hot sites (szpl0..: LD H/B,page), szv_sl elsewhere (the
#         two pages are not 3 apart as R_SETBUF's other slots are: they have their own stores at its end).
# The dirty-row loops (rzm1, rzl1) set IXL at every row, so their handlers (rzp, rz2, r_drg) find (IX+0) as before.
# Readers outside this file: R_RESETBUF and R_DISC2's table (65_gB6B5), R_FLARE's probe (66_gB6S).  The bytes the
# R_DISCL / R_DISCR pages in f_discdirty (61_frame2 gz_dd).  The bytes the arrays leave (&1375-&14F4 and &1675-&17F4)
# are fixed-data holes (link.py AREAS).
XDATA.append((0x1300,['szsr0:','  DS 192,0'],False))
XDATA.append((0x1600,['szsr1:','  DS 192,0'],False))
XDATA.append((0x1400,['szsl0:','  DS 192,255'],False))
XDATA.append((0x1700,['szsl1:','  DS 192,255'],False))
_szixh='LD A,(LB5_99C9)\nOR A\nLD A,HIGH(szsr0)\nJR Z,$+4\nLD A,HIGH(szsr1)\nLD IXH,A\n'
_szsl=lambda r:f'LD A,(szv_sl+1)\nLD {r},A\n'
def _sx(k,o,r,n=1):
    b,t=OV[k]; c=t.count(o); assert c==n,(k,o,c)
    OV[k]=(b,t.replace(o,r))
_K=('B5d',0x8242)
for _o,_r,_n in (
 # r_dmb's head: IXH only
 ('LD A,C\nLD (rzm_st+1),A\nADD A,213\nLD IXL,A\nLD A,(szv_ix)\nADC A,0\nLD IXH,A\n','LD A,C\nLD (rzm_st+1),A\n'+_szixh,1),
 # the row loop: no INC IX; the old left end through its page (H, L = row), the old right end through IXH
 ('szm_nx:\nINC C\nINC IX\nszm_lp:\n','szm_nx:\nINC C\nszm_lp:\n',1),
 ('LD D,A\nLD B,(IX+0x60)\nCP B\nJP NZ,sz1_cf\nLD A,(IX-0x60)\nCP E\nJR Z,szm_nx\nLD H,A\nJP tzrf\n',
  'LD D,A\nszpl0:\nLD H,HIGH(szsl0)\nLD B,(HL)\nCP B\nJP NZ,sz1_cf\nLD A,IXH\nLD H,A\nLD A,(HL)\nCP E\nJR Z,szm_nx\nLD H,A\nJP tzrf\n',1),
 ('szm_nz:\nLD D,A\nINC B\nLD A,(BC)\nCP (IX+0x60)\nJR NZ,szm_spc\nLD H,HIGH(LB7_BF00)\nLD A,(HL)\nCP (IX-0x60)\nJR NZ,szm_spc\n',
  'szm_nz:\nLD D,A\nINC B\nLD A,(BC)\nszpl1:\nLD H,HIGH(szsl0)\nCP (HL)\nJR NZ,szm_spc\nLD B,IXH\nLD A,(BC)\nLD H,HIGH(LB7_BF00)\nCP (HL)\nJR NZ,szm_spc\n',1),
 # szg
 ('JP NZ,szg_x\nLD A,(IX+0x60)\nINC A\nJP Z,tzoe\n','JP NZ,szg_x\nszpl2:\nLD H,HIGH(szsl0)\nLD L,C\nLD A,(HL)\nINC A\nJP Z,tzoe\n',1),
 ('JP Z,szr\nLD A,(IX+0x60)\nINC A\nJP Z,tzoe\n','JP Z,szr\nLD HL,(szv_sl)\nLD L,C\nLD A,(HL)\nINC A\nJP Z,tzoe\n',1),
 ('LD IYL,A\nLD A,(IX+0x60)\nLD IYH,A\nLD A,E\nJR szg_cc\n','LD IYL,A\n'+_szsl('B')+'LD A,(BC)\nLD IYH,A\nLD A,E\nJR szg_cc\n',1),
 ('LD IYL,A\nLD A,(IX+0x60)\nLD IYH,A\nszg3_cs:\n','LD IYL,A\nLD HL,(szv_sl)\nLD L,C\nLD A,(HL)\nLD IYH,A\nszg3_cs:\n',1),
 ('szg_rz:\nCALL rzp\n','szg_rz:\nLD IXL,C\nCALL rzp\n',1),
 # szr
 ('JP C,szg_rz\nLD L,(IX+0x60)\nLD H,(IX-0x60)\nLD (IX+0x60),D\nLD (IX-0x60),E\nLD A,L\n',
  'JP C,szg_rz\nLD IXL,C\n'+_szsl('B')+'LD A,(BC)\nLD L,A\nLD A,D\nLD (BC),A\nLD H,(IX+0)\nLD (IX+0),E\nLD A,L\n',1),
 ('szr_bx:\nLD A,IXL\nSUB 0xD5\nLD C,A\nLD L,C\n','szr_bx:\nLD C,IXL\nLD L,C\n',1),
 # the row after a strip
 ('LD A,IXL\nSUB 0xD4\nLD C,A\nINC IX\nJP szm_lp\n','LD C,IXL\nJP szm_nx\n',7),
 # sz1 (the row in IXL, it was IYL; B = the old left end still, from the loop)
 ('sz1_f:\nLD IYL,C\n','sz1_f:\n',1),
 ('LD (szw_b+1),HL\nLD H,(IX-0x60)\nLD L,(IX+0x60)\nLD A,E\nCP D\nJP C,sz1_emp\nLD (IX-0x60),E\nLD (IX+0x60),D\nLD A,H\nCP L\n',
  'LD (szw_b+1),HL\nLD H,(IX+0)\nLD L,B\nLD A,E\nCP D\nJP C,sz1_emp\nLD (IX+0),E\nszpl3:\nLD B,HIGH(szsl0)\nLD A,D\nLD (BC),A\nLD A,H\nCP L\n',1),
 ('sz1_emp:\nLD (IX+0x60),255\nLD (IX-0x60),0\nLD A,H\nCP L\n','sz1_emp:\nLD (IX+0),0\nszpl4:\nLD B,HIGH(szsl0)\nLD A,255\nLD (BC),A\nLD A,H\nCP L\n',1),
 ('szm_rl:\nLD C,IYL\nJP szm_nx\n','szm_rl:\nLD C,IXL\nJP szm_nx\n',1),
 ('POP DE\nLD C,IYL\nJR sz1_nw\n','POP DE\nLD C,IXL\nJR sz1_nw\n',1),
 # the dirty-row loop
 ('rzm1_lp:\nLD B,0x0F\nLD A,(BC)\nCP (IX+0x60)\nJR NZ,rzm1_ch\nLD L,C\nLD H,HIGH(LB7_BF00)\nLD A,(HL)\nCP (IX-0x60)\nJR NZ,rzm1_ch\n',
  'rzm1_lp:\nLD IXL,C\nLD B,0x0F\nLD A,(BC)\nLD HL,(szv_sl)\nLD L,C\nCP (HL)\nJR NZ,rzm1_ch\nLD H,HIGH(LB7_BF00)\nLD A,(HL)\nCP (IX+0)\nJR NZ,rzm1_ch\n',1),
 ('rzm1_nx:\nINC C\nINC IX\n','rzm1_nx:\nINC C\n',1),
 ('LD E,C\nLD H,0x0F\nLD L,C\nLD A,(HL)\nAND (IX+0x60)\nINC A\nJR NZ,rzm_gg\n','LD E,C\nLD HL,(szv_sl)\nLD L,C\nLD A,(HL)\nLD H,0x0F\nAND (HL)\nINC A\nJR NZ,rzm_gg\n',1),
 # szq: the row in IXL (no szqrow); the old left end read and the new one stored from the main set (C = row still:
 # no strip yet), the flags and the old end kept in AF' round the store
 ('LD A,C\nLD (szqrow+1),A\n','LD IXL,C\n',5),
 ('szqrow:\nLD C,0\n','LD C,IXL\n',1),
 ('szq_x:\nEXX\nLD A,(szqrow+1)\nLD C,A\nJP szm_nx\n','szq_x:\nEXX\nLD C,IXL\nJP szm_nx\n',1),
 ('szq1c_go:\nLD A,(IX+0x60)\nCP B\nJR Z,szq1c_n0\nLD (IX+0x60),B\n',"szq1c_go:\nEXX\nszpl5:\nLD B,HIGH(szsl0)\nLD A,(BC)\nEXX\nCP B\nJR Z,szq1c_n0\nEX AF,AF'\nLD A,B\nEXX\nLD (BC),A\nEXX\nEX AF,AF'\n",1),
 ('szq2c_go:\nLD A,(IX+0x60)\nCP B\nJR Z,szq2c_n0\nLD (IX+0x60),B\n',"szq2c_go:\nEXX\nszpl6:\nLD B,HIGH(szsl0)\nLD A,(BC)\nEXX\nCP B\nJR Z,szq2c_n0\nEX AF,AF'\nLD A,B\nEXX\nLD (BC),A\nEXX\nEX AF,AF'\n",1),
 ('szq3c_go:\nLD A,(IX+0x60)\nCP B\nJR Z,szq3c_n0\nLD (IX+0x60),B\n',"szq3c_go:\nEXX\n"+_szsl('B')+"LD A,(BC)\nEXX\nCP B\nJR Z,szq3c_n0\nEX AF,AF'\nLD A,B\nEXX\nLD (BC),A\nEXX\nEX AF,AF'\n",1),
 # tz1s / tz2s
 ('JP NC,szq3c\nLD A,E\nLD E,(HL)\nLD (HL),A\n','JP NC,szq3c\nLD IXL,C\nLD A,E\nLD E,(HL)\nLD (HL),A\n',1),
 ('tz2s:\nLD B,0x0E\n','tz2s:\nLD IXL,C\nLD B,0x0E\n',1),
 ('CALL szw\nLD A,IXL\nSUB 0xD5\nLD C,A\nLD B,0x1D\n','CALL szw\nLD C,IXL\nLD B,0x1D\n',1),
 ('tz2_n2:\nLD A,IXL\nSUB 0xD5\nLD C,A\n','tz2_n2:\nLD C,IXL\n',1),
 # tzoe
 ('LD B,0x0F\nLD A,(BC)\nLD (IX+0x60),A\nLD D,A\nLD L,C\nLD H,HIGH(LB7_BF00)\nLD A,(HL)\nLD (IX-0x60),A\nLD E,A\nPOP HL\n',
  'LD IXL,C\nLD B,0x0F\nLD A,(BC)\nLD D,A\nLD HL,(szv_sl)\nLD L,C\nLD (HL),A\nLD H,HIGH(LB7_BF00)\nLD A,(HL)\nLD (IX+0),A\nLD E,A\nPOP HL\n',1),
 ('tzoe_x:\nLD A,IXL\nSUB 0xD5\nLD C,A\nJP szm_nx\n','tzoe_x:\nLD C,IXL\nJP szm_nx\n',1),
 # tzrf / sz1_cf / tzl / tzl_1: the row into IXL at their heads (every strip tail they reach ends with LD C,IXL)
 ('tzrf:\nLD A,H\nCP D\nJR C,tz_d1\nLD A,E\nCP D\nJR C,tz_d1\nLD (IX-0x60),E\nCP H\n','tzrf:\nLD IXL,C\nLD A,H\nCP D\nJR C,tz_d1\nLD A,E\nCP D\nJR C,tz_d1\nLD B,IXH\nLD (BC),A\nCP H\n',1),
 ('sz1_cf:\nLD H,(IX-0x60)\n','sz1_cf:\nLD IXL,C\nLD H,(IX+0)\n',1),
 ('JR C,tz_d1\nLD (IX-0x60),E\nLD (IX+0x60),D\nCP H\nJR NC,tzh_ge\n','JR C,tz_d1\nLD B,IXH\nLD (BC),A\nszpl7:\nLD B,HIGH(szsl0)\nLD A,D\nLD (BC),A\nLD A,E\nCP H\nJR NC,tzh_ge\n',1),
 ('JR NC,tzb_lb\nLD A,IXL\nSUB 0xD5\nLD C,A\nLD B,0x0E\n','JR NC,tzb_lb\nLD C,IXL\nLD B,0x0E\n',1),
 ('JP C,sz1_d\nLD (IX+0x60),D\nLD A,D\nCP L\nJR NC,tzl_b\n','JP C,sz1_d\n'+_szsl('B')+'LD A,D\nLD (BC),A\nCP L\nJR NC,tzl_b\n',1),
 # the table block's second hole: LB5d_82C2 is a byte longer, szq_x two shorter
 ('DS 5,0\n ASSERT $==szpt+0x80\n','DS 6,0\n ASSERT $==szpt+0x80\n',1),
 ('szv_b:\nDB 0,HIGH(LB5_9000)\n','szv_b:\nDB 0,HIGH(LB5_9000)\nszv_sl:\nDB 0,HIGH(szsl0)\n',1)):
    _sx(_K,_o,_r,_n)
_b,_t=OV[_K]
assert '(IX+0x60)' not in _t and 'szqrow' not in _t and 'INC IX' not in _t and 'LD A,IXL' not in _t
_n=_t.count("(IX-0x60)"); assert _n==18,_n     # szg_oz / szg_oy / szg3 and szq's chains: the old right end, the row in IXL
OV[_K]=(_b,_t.replace('(IX-0x60)','(IX+0)'))
# rzp (rzp_sg, rzp_df, rzpst, rzld)
_K=('B5d',0x8507)
for _o,_r,_n in (
 ('CALL rzldc\nLD A,(IX+0x60)\nLD (rzO),A\n','CALL rzldc\nLD HL,(szv_sl)\nLD L,C\nLD A,(HL)\nLD (rzO),A\n',1),
 ('LD (rzok),HL\nLD A,(IX+0x60)\nINC A\n','LD (rzok),HL\nLD HL,(szv_sl)\nLD L,C\nLD A,(HL)\nINC A\n',1),
 ('LD B,0x0F\nLD A,(BC)\nLD (IX+0x60),A\nLD L,C\nLD H,HIGH(LB7_BF00)\n','LD B,0x0F\nLD A,(BC)\nLD HL,(szv_sl)\nLD L,C\nLD (HL),A\nLD H,HIGH(LB7_BF00)\n',1),
 ('rzld:\nLD A,(IX+0x60)\nLD (rzO),A\n','rzld:\nLD HL,(szv_sl)\nLD L,C\nLD A,(HL)\nLD (rzO),A\n',1)):
    _sx(_K,_o,_r,_n)
_b,_t=OV[_K]; assert '(IX+0x60)' not in _t and _t.count('(IX-0x60)')==3
OV[_K]=(_b,_t.replace('(IX-0x60)','(IX+0)'))
# r_dla / r_dlb's loop (rzl1)
_K=('B5d',0x8846)
for _o,_r,_n in (
 ('LD A,C\nADD A,213\nLD IXL,A\nLD A,(szv_ix)\nADC A,0\nLD IXH,A\nrzl1_lp:\n',_szixh+'rzl1_lp:\nLD IXL,C\n',1),
 ('LD B,0x0F\nLD A,(BC)\nCP (IX+0x60)\nJR NZ,rzl1_ch\nLD L,C\nLD H,HIGH(LB7_BF00)\nLD A,(HL)\nCP (IX-0x60)\nJR NZ,rzl1_ch\nrzl1_nx:\nINC C\nINC IX\n',
  'LD B,0x0F\nLD A,(BC)\nLD HL,(szv_sl)\nLD L,C\nCP (HL)\nJR NZ,rzl1_ch\nLD H,HIGH(LB7_BF00)\nLD A,(HL)\nCP (IX+0)\nJR NZ,rzl1_ch\nrzl1_nx:\nINC C\n',1),
 ('LD H,0x0F\nLD L,C\nLD A,(HL)\nAND (IX+0x60)\n','LD HL,(szv_sl)\nLD L,C\nLD A,(HL)\nLD H,0x0F\nAND (HL)\n',1)):
    _sx(_K,_o,_r,_n)
assert 'IX+0x60' not in OV[_K][1] and 'IX-0x60' not in OV[_K][1] and 'INC IX' not in OV[_K][1]
# rz2 (B = R_DISCL's page from its head to the stores, C = row)
_K=('B5d',0x88B2)
for _o,_r,_n in (
 ('LD E,A\nLD H,(IX-0x60)\nLD L,(IX+0x60)\nCP D\nJP C,rz2_emp\nLD (IX-0x60),E\nLD (IX+0x60),D\nLD A,H\nCP L\n',
  'LD E,A\nLD H,(IX+0)\n'+_szsl('B')+'LD A,(BC)\nLD L,A\nLD A,E\nCP D\nJP C,rz2_emp\nLD (IX+0),E\nLD A,D\nLD (BC),A\nLD A,H\nCP L\n',1),
 ('rz2_emp:\nLD (IX+0x60),255\nLD (IX-0x60),0\nLD A,H\nCP L\n','rz2_emp:\nLD (IX+0),0\nLD A,255\nLD (BC),A\nLD A,H\nCP L\n',1)):
    _sx(_K,_o,_r,_n)
assert 'IX+0x60' not in OV[_K][1] and 'IX-0x60' not in OV[_K][1]
# r_drg (tzdg): the four entries of its row each from its own table; the stores through IXH (no IXL: E = the row)
_K=('B5d',0x8A02)
for _o,_r,_n in (
 ('LD HL,(szv_dl)\nADD HL,BC\nLD C,0xC0\nLD D,(HL)\nADD HL,BC\nLD E,(HL)\nADD HL,BC\nLD A,(HL)\nADD HL,BC\nLD B,(HL)\nLD C,A\nEXX\n',
  'LD HL,(szv_dl)\nADD HL,BC\nLD D,(HL)\nLD HL,(szv_dr)\nADD HL,BC\nLD E,(HL)\nLD HL,(szv_sl)\nLD L,C\nLD B,(HL)\nLD A,IXH\nLD H,A\nLD C,(HL)\nEXX\n',1),
 ('LD B,0\nLD HL,(LB5_ABC8)\nLD (IX+0x60),L\nLD (IX-0x60),H\n','LD HL,(LB5_ABC8)\n'+_szsl('B')+'LD A,L\nLD (BC),A\nLD B,IXH\nLD A,H\nLD (BC),A\nLD B,0\n',1)):
    _sx(_K,_o,_r,_n)
for _k,(_b,_t) in OV.items():
    if _k[0] in ('B5','B5d') and _k!=('B5',0x9660): assert 'IX+0x60' not in _t and 'IX-0x60' not in _t and 'szv_ix' not in _t.replace('szv_ix:\nDB 19\n',''),_k
# R_SETBUF again: szv_ix (R_DISCR + &60's page) is no longer read; R_DISCL's page into its sites (C = the buffer)
rzbuf[:]=[e for e in rzbuf if e[0]!='szv_ix']
_t=_szsetbuf(); assert _t.endswith('RET\n') and _t.count('RET\n')==1 and 'LD C,A\n' in _t
O('B5',0x9660,0x9762,_t[:-4]+'LD A,C\nOR A\nLD A,HIGH(szsl0)\nJR Z,$+4\nLD A,HIGH(szsl1)\n'+''.join(f'LD ({_l}+1),A\n' for _l in ('szpl0','szpl1','szpl2','szpl3','szpl4','szpl5','szpl6','szpl7','szv_sl'))+'RET\n')
# ---- (parity, disc) tzl: a one-colour row with both ends moved (12.9 rows/iter).  The left end's strip is known
# before the right end's is drawn (the WL test is the same compare: nl < ol a colour strip nl..ol-1, else a black
# one ol..nl-1), so each case keeps its own strip's ends (IYH / IYL, or D where the first strip keeps it) and
# goes straight to its tail: no second compare.  The second strip finds the row's base in HL as the first left
# it (a strip moves L inside the row's 64 bytes only and keeps H): szwt_m / szkt_m mask L back to the row's
# first byte, in place of a PUSH / POP of the base (szwt / szkt, 4.5 strips/iter, pass through the mask too).
_K=('B5d',0x8242)
_b,_t=OV[_K]
_i=_t.index('LD A,E\nCP H\nJR NC,tzh_ge\n')+len('LD A,E\nCP H\nJR NC,tzh_ge\n'); _j=_t.index('tzl_1:\n')
_tzbase='LD H,HIGH zrl\nLD L,C\nLD C,A\nLD A,(HL)\nINC H\nLD H,(HL)\nLD L,A\n'
_tzcol='LD B,0x0E\nLD A,(BC)\nRLCA\nADD A,HIGH(szcol)\nLD B,A\nLD A,(BC)\n'
assert _t[_i:_j]==('LD A,H\nOR 3\nLD B,0x1D\nLD (BC),A\nLD A,D\nCP L\nJR C,$+3\nLD A,L\nAND 0xFC\nLD B,0x10\nLD (BC),A\nLD A,L\nLD IYL,A\nLD A,E\nINC A\nLD E,H\n'
    +_tzbase+'PUSH HL\nCALL szk_h\nLD A,D\nCP IYL\nJR NC,tzb_lb\nLD C,IXL\n'+_tzcol+'LD C,D\nLD D,A\nLD A,IYL\nDEC A\nLD E,A\nPOP HL\nJP szwt_h\n'
    'tzh_ge:\nOR 3\nLD B,0x1D\nLD (BC),A\nLD A,D\nCP L\nJR C,$+3\nLD A,L\nAND 0xFC\nLD B,0x10\nLD (BC),A\nLD A,L\nLD IYL,A\n'+_tzcol+'LD IYH,D\nLD D,A\nLD A,H\nINC A\n'
    +_tzbase+'PUSH HL\nCALL szw_h\nLD A,IYH\nCP IYL\nJR NC,tzb_lb\nLD C,A\nLD A,IYL\nDEC A\nLD E,A\nPOP HL\nJP szwt_h\ntzb_lb:\nDEC A\nLD E,A\nLD C,IYL\nPOP HL\nJP szkt_h\n'),_t[_i:_j]
_t=_t[:_i]+('''; the new right end left of the old one: black nr+1..or, then the left end (D = nl: szk keeps it)
LD A,H
OR 3
LD B,0x1D
LD (BC),A
LD A,D
CP L
JR NC,tzl_k
AND 0xFC
LD B,0x10
LD (BC),A
LD A,L
DEC A
LD IYL,A
LD A,E
INC A
LD E,H
'''+_tzbase+'''CALL szk_h
LD C,IXL
'''+_tzcol+'''LD C,D
LD D,A
LD E,IYL
JP szwt_m
tzl_k:
LD A,L
LD IYL,A
AND 0xFC
LD B,0x10
LD (BC),A
LD A,E
INC A
LD E,H
'''+_tzbase+'''CALL szk_h
LD E,D
DEC E
LD C,IYL
JP szkt_m
; the new right end right of the old one: the colour or+1..nr, then the left end (in the same colour, or black)
tzh_ge:
OR 3
LD B,0x1D
LD (BC),A
LD A,D
CP L
JR NC,tzh_k
AND 0xFC
LD B,0x10
LD (BC),A
LD IYH,D
LD A,L
DEC A
LD IYL,A
'''+_tzcol+'''LD D,A
LD A,H
INC A
'''+_tzbase+'''CALL szw_h
LD C,IYH
LD E,IYL
JP szwt_m
tzh_k:
LD A,L
LD IYL,A
AND 0xFC
LD B,0x10
LD (BC),A
LD A,D
DEC A
LD IYH,A
'''+_tzcol+'''LD D,A
LD A,H
INC A
'''+_tzbase+'''CALL szw_h
LD C,IYL
LD E,IYH
JP szkt_m
''')+_t[_j:]
assert 'tzb_lb' not in _t and 'POP HL\nJP sz' not in _t
for _w in ('szwt','szkt'):
    _o=f'{_w}:\nLD HL,(szw_b+1)\n{_w}_h:\n'; assert _t.count(_o)==1,_w
    _t=_t.replace(_o,f'{_w}:\nLD HL,(szw_b+1)\n{_w}_m:\nLD A,L\nAND 0xC0\nLD L,A\n{_w}_h:\n')
    assert f'JP {_w}_h\n' not in _t and f'CALL {_w}_h\n' not in _t
OV[_K]=(_b,_t)
# ---- (parity, disc) tests that cannot take, by the spans' form: an empty span is 255, 0 at both ends, new
# (R_NDISCL / R_NDISCR: f_discspans, R_DISCROWS' and f_disc2's fills; the clamps' note above) and old (every store of
# R_DISCL / R_DISCR is a new span as it stood, or 255, 0).  So a row with one end the same and the other not has
# neither span empty (255 = 255 would make both empty, and then 0 = 0 at the other end), and they overlap:
#   tzrf (the left end the same, 8.3 rows/iter): no old-right < new-left or new-empty test, as the Master's r_dpr
#     (its D3) has none; and its grown / shrunk test is the loop's own CP E (old - new: NC = shrunk), still in F;
#   tzl_1 (the right end the same): no new-empty or new-right < old-left test;
#   the new span empty (sz1_emp, 2.4 rows/iter: reached only from sz1_cf, the left end changed, so the old span is
#     there): its own path from sz1_cf (sz1_ne: the stores, WR, then tzrf's black tail tzr_bm with the old span as
#     the strip), without sz1_f's row-base store and reload and szkt's; sz1_f, now reached only from tzl's two
#     "apart" exits (the new span there), loses its new-empty test.
# tzrf's block follows the loop's own test (it was a JP away: 3 NOPs a row).  None of the tests took in the gate.
_K=('B5d',0x8242)
for _o,_r,_n in (
 ('tzrf:\nLD IXL,C\nLD A,H\nCP D\nJR C,tz_d1\nLD A,E\nCP D\nJR C,tz_d1\nLD B,IXH\nLD (BC),A\nCP H\nJR C,tzr_b\n','tzrf:\nLD IXL,C\nLD A,E\nLD B,IXH\nLD (BC),A\nJR NC,tzr_b\n',1),
 ('tzl_1:\nLD L,B\nCP D\nJP C,sz1_d\nLD A,E\nCP L\nJP C,sz1_d\n','tzl_1:\nLD L,B\n',1),
 # sz1_cf's new-empty exit to its own path (sz1_ne), ending in tzrf's black tail (tzr_bm: A = x0, E = x1, WR written)
 ('LD L,B\nCP D\nJR C,tz_d1\nLD A,H\ntzl:\n','LD L,B\nCP D\nJR C,sz1_ne\nLD A,H\ntzl:\n',1),
 ('tz_d2f:\nJP tzl_1\nsz1_cf:\n','tz_d2f:\nJP tzl_1\nsz1_ne:\nLD (IX+0),0\nszpl4:\nLD B,HIGH(szsl0)\nLD A,255\nLD (BC),A\nLD A,H\nOR 3\nLD B,0x1D\nLD (BC),A\nLD E,H\nLD A,L\nJP tzr_bm\nsz1_cf:\n',1),
 ('LD H,(IX+0)\nLD L,B\nLD A,E\nCP D\nJP C,sz1_emp\nLD (IX+0),E\n','LD H,(IX+0)\nLD L,B\nLD (IX+0),E\n',1),
 ('; new empty: sl, sr = 255, 0; the old span black (if any)\nsz1_emp:\nLD (IX+0),0\nszpl4:\nLD B,HIGH(szsl0)\nLD A,255\nLD (BC),A\nLD A,H\nCP L\nJR C,szm_rl\nLD A,L\nAND 0xFC\nLD B,0x10\nLD (BC),A\nLD A,H\nOR 3\nLD B,0x1D\nLD (BC),A\nLD C,L\nLD E,H\nJP szkt\n','',1)):
    _sx(_K,_o,_r,_n)
_b,_t=OV[_K]
_i=_t.index('tzrf:\n'); _j=_t.index('JP szkx\n',_t.index('tzr_bm:\n',_i))+len('JP szkx\n')
_blk=_t[_i:_j]
assert _t[_j:].startswith('tz_d1:\nJP sz1_d\n') and _t[:_i].endswith('JP szm_nx\n') and _blk.count('tzr_cm:\n')==1 and _blk.count('tzr_b:\n')==1
_t=_t[:_i]+_t[_j:]
assert _t.count('CP E\nJR Z,szm_nx\nLD H,A\nJP tzrf\n')==1 and _t.count('tzrf')==1
OV[_K]=(_b,_t.replace('CP E\nJR Z,szm_nx\nLD H,A\nJP tzrf\n','CP E\nJR Z,szm_nx\nLD H,A\n'+_blk))
# ---- (parity, disc, pass 4) the old right end's page patched into the two hot reads (R_SETBUF, as szpl*): the
# loop's one-colour test (17 rows/iter: LD A,IXH : LD H,A, 3 NOPs, for LD H,page, 2) and sz1_cf (19.3 rows/iter:
# LD H,(IX+0), 5 NOPs, for LD H,page : LD H,(HL), 4; L = C there, the loop's LD L,C, and IXL is still set for the
# handlers after it).  R_SETBUF's szpl run leaves Z (OR A: buffer 0) in F for the two stores.
_sx(_K,'CP B\nJP NZ,sz1_cf\nLD A,IXH\nLD H,A\nLD A,(HL)\nCP E\n','CP B\nJP NZ,sz1_cf\nszpr0:\nLD H,HIGH(szsr0)\nLD A,(HL)\nCP E\n')
_sx(_K,'sz1_cf:\nLD IXL,C\nLD H,(IX+0)\n','sz1_cf:\nLD IXL,C\nszpr1:\nLD H,HIGH(szsr0)\nLD H,(HL)\n')
_sx(('B5',0x9660),'LD (szv_sl+1),A\nRET\n','LD (szv_sl+1),A\nLD A,HIGH(szsr0)\nJR Z,$+4\nLD A,HIGH(szsr1)\nLD (szpr0+1),A\nLD (szpr1+1),A\nRET\n')
# tzl_1 (the right end the same, 1.9 rows/iter) in place of its trampoline tz_d2f, in JR range of sz1_cf
_b,_t=OV[_K]
_i=_t.index('tzl_1:\n'); _j=_t.index('JP tzr_bm\n',_t.index('tzl_b:\n',_i))+len('JP tzr_bm\n')
_blk=_t[_i:_j]; assert _blk.count('JP ')==2 and _t.count('tz_d2f')==2
_t=_t[:_i]+_t[_j:]
assert _t.count('tz_d2f:\nJP tzl_1\n')==1 and _t.count('JR Z,tz_d2f\n')==1
OV[_K]=(_b,_t.replace('tz_d2f:\nJP tzl_1\n',_blk).replace('JR Z,tz_d2f\n','JR Z,tzl_1\n'))
# sz1_f (tzl's two "apart" exits, 2.1 rows/iter, nearly all sz1_on: one strip, the new span): the row's base is
# found at the strip (sz1_nw, into HL for szwt_h) instead of stored in szw_b at the head and loaded back by szwt
# with its mask (-14 a row); the rare overlapping case (sz1_ap: szk through szw_b) stores it on its own way in.
_zb='LD H,HIGH zrl\nLD L,C\nLD A,(HL)\nINC H\nLD H,(HL)\nLD L,A\n'
_sx(_K,'sz1_f:\n'+_zb+'LD (szw_b+1),HL\nLD H,(IX+0)\n','sz1_f:\nLD H,(IX+0)\n')
_sx(_K,'JR sz1_ap\nszm_rl:\n','PUSH HL\n'+_zb+'LD (szw_b+1),HL\nPOP HL\nJR sz1_ap\nszm_rl:\n')
_sx(_K,'LD B,A\nLD A,(BC)\nLD C,D\nLD D,A\nJP szwt\n','LD B,A\nLD A,(BC)\nLD H,HIGH zrl\nLD L,C\nLD C,D\nLD D,A\nLD A,(HL)\nINC H\nLD H,(HL)\nLD L,A\nJP szwt_h\n')
# the strips' right end byte: r_rm's page is r_lm's less one (asserted with the tables), so where B still holds
# r_lm's page (the left byte's mask taken into C, as rzs does, not B) the right byte's is DEC B (1 NOP) for
# LD B,HIGH(LB5_9F00) (2): the two-byte strips (szw_m, szwx_m, szk_m, szkx_m, ~30/iter) and the runs' last byte
# (szw_l, szk_l: ~29/iter; rzs enters szw_lw with B = r_lm's page too)
_lm='LD B,HIGH(LB5_9E00)\nLD A,(BC)\n'
_sx(_K,_lm+'LD B,A\nLD A,D\nXOR (HL)\nAND B\nXOR (HL)\nLD (HL),A\nINC L\nLD B,HIGH(LB5_9F00)\nLD C,E\n',
       _lm+'LD C,A\nLD A,D\nXOR (HL)\nAND C\nXOR (HL)\nLD (HL),A\nINC L\nDEC B\nLD C,E\n',2)
_sx(_K,_lm+'CPL\nAND (HL)\nLD (HL),A\nINC L\nLD B,HIGH(LB5_9F00)\nLD C,E\n',_lm+'CPL\nAND (HL)\nLD (HL),A\nINC L\nDEC B\nLD C,E\n',2)
_sx(_K,_lm+'LD B,A\nLD A,D\nXOR (HL)\nAND B\nXOR (HL)\nszw_lw:\n',_lm+'LD C,A\nLD A,D\nXOR (HL)\nAND C\nXOR (HL)\nszw_lw:\n')
_sx(_K,'szw_l:\nLD B,HIGH(LB5_9F00)\nLD C,E\n','szw_l:\nDEC B\nLD C,E\n')
_sx(_K,'szk_l:\nLD B,HIGH(LB5_9F00)\nLD C,E\n','szk_l:\nDEC B\nLD C,E\n')
# the sentinel row (szm_go) planted as a count of its own (&40, or &C0 where the old row holds &40: szpt non-zero, and
# not the old value) in place of the old value's complement, so it goes on to szg_x like the rare special counts,
# where its test now is: the 13.1 changed rows an iteration no longer pay szm_ch's LD A,C / CP end / RET Z (5 NOPs);
# szg_x's 3.3 rows and the sentinel's head do.  The room in hole 1 is szg's old variables (szgok..szgN, 17 bytes,
# unread) and szv_ix (unread since pass 1).
_b,_t=OV[_K]
for _o,_r in (('LD A,(HL)\nCPL\nLD H,0x0E\n','LD A,(HL)\nCP 0x40\nLD A,0x40\nJR NZ,$+4\nLD A,0xC0\nLD H,0x0E\n'),
              (_szgv,''),('szv_ix:\nDB 19\n;-\n ASSERT $==szpt+0x40\n','DS 11,0\n;-\n ASSERT $==szpt+0x40\n'),
              ('szm_ch:\nLD E,A\nLD A,C\nszm_e2:\nCP 0\nRET Z\nLD D,(HL)\n','szm_ch:\nLD E,A\nLD D,(HL)\n'),
              ('szg_x:\nLD A,D\nCP 0x40\n','szg_x:\nLD A,C\nszm_e2:\nCP 0\nRET Z\nLD A,D\nCP 0x40\n')):
    assert _t.count(_o)==1,_o; _t=_t.replace(_o,_r)
OV[_K]=(_b,_t)
if _os.environ.get('SZTXT'):
    _os.makedirs(_os.environ['SZTXT'],exist_ok=True)
    for (_m,_a),(_b,_t) in OV.items():
        if 'IX' in _t or '0x1375' in _t or '0x1435' in _t or 'szv_d' in _t:
            open(f"{_os.environ['SZTXT']}/{_m}_{_a:04X}.txt",'w').write(_t)
