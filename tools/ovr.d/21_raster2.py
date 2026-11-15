# Native Z80 disc renderer, second generation (label prefix rz).  Exec'd after 20_raster.py: its O()s
# replace some of 20's ranges.  Conventions inside: C = row, IX = R_DISCR(buf) + &60 + row
# ((IX-&60) = sr, (IX+&60) = sl), IYL = row, IYH = the disc colour byte.
# Per-buffer constants are SMC slots set by R_SETBUF (rzbuf list below).

_RZSR=(0x13D5,0x16D5)          # R_DISCR0/1 + &60
_RZSL=(0x14,0x17)              # page of R_DISCL0/1 (low byte &35 + row: no page crossing)
rzbuf=[]                       # (slot label, value buf 0, value buf 1): LD (slot),A
def rzslot(name,v0,v1):
    rzbuf.append((name,v0,v1)); return name

# ---- r_dp2: one-colour disc row.  Only the difference of old and new spans is written.
# rz2: C = row, IX set, IYH = colour; (23) = row.  Returns C = row, B = D = 0.
rzslot('rz2_ixh+1',_RZSR[0]>>8,_RZSR[1]>>8)
_RZ2=f'''LD A,C
LD (23),A
LB5d_88B1:
LD A,C
ADD A,{_RZSR[0]&255}
LD IXL,A
rz2_ixh:
LD A,{_RZSR[0]>>8}
ADC A,0
LD IXH,A
LD A,C
RRCA
LD A,(14)
JR NC,rz2_c
LD A,(15)
rz2_c:
LD IYH,A
rz2:
LD IYL,C
LD A,(10)
LD D,A
LD B,0x0F
LD A,(BC)
CP D
JR C,rz2_a
LD D,A
rz2_a:
LD A,C
ADD A,0x35
LD L,A
LD H,0x11
LD A,(11)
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
LD A,(LB5_99BB)
CP C
JR C,rz2_t
LD A,C
LD (LB5_99BB),A
rz2_t:
LD A,C
LD (LB5_99BC),A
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
CALL zspan_y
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
CALL zspan_y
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
CALL zspan_y
POP DE
rz2_nw:
LD C,D
LD D,IYH
LD A,IYL
LD L,A
CALL zspan_y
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
CALL zspan_y
JR rz2_x
rz2_pw:
LD A,(LB5_99BB)
CP C
JR C,rz2_p1
LD A,C
LD (LB5_99BB),A
rz2_p1:
LD A,C
LD (LB5_99BC),A
RET
'''
O('B5d',0x88AF,0x89FF,'; zrl via zspan\n'+_RZ2+_dum('OB5d_88C0','OB5d_88C5'))

# ---- R_SETBUF: 20_raster.py's operand patching, then this file's per-buffer slots
def _rzsetbuf():
    t0=''.join(f'LD A,{v0}\nLD ({n}),A\n' for n,v0,v1 in rzbuf)
    t1=''.join(f'LD A,{v1}\nLD ({n}),A\n' for n,v0,v1 in rzbuf)
    return ('AND 1\nLD HL,LB5_99AE\nCP (HL)\nRET Z\nLD (HL),A\nLD C,A\n'+_patch('B5',0x966A,0x9767)+
            'LD A,C\nOR A\nJR NZ,rzsb1\n'+t0+'JP LB5_97FE\nrzsb1:\n'+t1+'JP LB5_97FE\n')

# (keep last: every rzslot above must exist before this)
O('B5',0x9662,0x976A,_rzsetbuf())
