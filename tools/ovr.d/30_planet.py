_PRIV={0xB1AD:'pzv_a32',0xB1AF:'pzv_a32+2',0xB1B1:'pzv_a32+4',0xB1B3:'pzv_a32+6',0xB22B:'pzv_tw',0xB22D:'pzv_tw+2'}
# Native Z80 for the planet circle engine (gfx-merid.asm), map B7.
# PC_ROWS: the disc layer's boundaries from the records.  Exec'd with x6z's globals by link.py.
#
# The row loop's state differs from the 6502's: instead of D and H it steps E = D - H - 1/8 (24 bits),
# so s only needs looking at when E goes negative.  H is never kept: H(s) = s(s-1)/2 is exactly the sum of
# the steps still to come, so if s runs out before E is positive then E + H < 0 is the "past the ellipse" test.
for _a in (0xB5A0,0xB5A1,0xB5BD,0xBB0E,0xBB10):
    if _a not in _PRIV: refs['B7'].add(_a)
_PC_N,_PC_INV,_PCB='LB7_B5A0','LB7_B5A1','LB7_B5BD'
OV.pop(('B7',0xAE8B),None)      # pcr11 lives inside the range replaced below

# zero page scratch (&10-&27: the frame has saved it)
_Z=dict(zlt=0x10,tk=0x10,zltn=0x18,zlo=0x19,zhi=0x1A,zbd=0x1B,zbu=0x1C,zfd=0x1D,zfu=0x1E,zke=0x1F,
        zK=0x20,zm1=0x21,zm2=0x22,zyc=0x23,zpast=0x25,zrn=0x26)   # zyc 2 bytes

# A row's crossings: one copy of the routines per side, reached by JP from the row loop and leaving by JP to
# the loop's next part (down: zkU, up: zkE).  The row is in C (down: Yc + k) or B (up: Yc - k), both stepped
# by the loop; HL = the row's centre, D = s; A, E, H, L are scratch.  zpnc_* is zpn ending in RET (zrb_g's).
# zpn: insert x (E) into row L's sorted crossings, the count (2 count in A, its colour shifted out) not 0;
# HL = R_NDN + L.  The row is only ever in L (the NDX3 address, &1AC0 + L, is made with L kept on the stack).
def _zpn(n,E,ENC):
    nx='LD A,L\nADD A,0xC0\nLD L,A\nLD A,0x1A\nADC A,0\nLD H,A'
    return f'''zpn{n}:
CP 4
JR NC,zpn2{n}
INC (HL)
LD H,0x18
LD A,E
CP (HL)
JR C,zp1m{n}
INC H
LD (HL),E
{E}
zpn2{n}:
JR NZ,zpn3{n}
INC (HL)
LD H,0x19
LD A,E
CP (HL)
JR C,zp2m{n}
LD H,0x1A
LD (HL),E
{E}
zpn3{n}:
CP 8
JR NC,zpo{n}
INC (HL)
zp3{n}:
LD H,0x1A
LD A,E
CP (HL)
JR C,zp3m{n}
{nx}
LD (HL),E
{E}
zp3m{n}:
LD A,(HL)
PUSH HL
PUSH AF
{nx}
POP AF
LD (HL),A
POP HL
LD H,0x19
LD A,E
CP (HL)
JR C,zp2m{n}
LD H,0x1A
LD (HL),E
{E}
zp2m{n}:
LD A,(HL)
LD H,0x1A
LD (HL),A
LD H,0x18
LD A,E
CP (HL)
JR C,zp1m{n}
INC H
LD (HL),E
{E}
zp1m{n}:
LD A,(HL)
LD (HL),E
INC H
LD (HL),A
{E}
zpo{n}:
DEC (HL)
PUSH HL
{nx}
LD A,E
CP (HL)
POP HL
{ENC}
JR zp3{n}
'''
def _rowside(s,R,X):
    def ex(cc=None): return f'JP {cc},{X}' if cc else f'JP {X}'
    def zpn(n,E,ENC): return _zpn(n,E,ENC)
    def body(lab):
        # x in E (0..255): left of the span's left end flips, right of its right end is dropped, else inserted
        return f'''LD L,{R}
LD H,HIGH({_NDR})
LD A,(HL)
CP E
LD H,0x0F
LD A,(HL)
JR C,zrlx_{s}
CP E
JR NC,zflip_{s}
DEC H
LD A,(HL)
ADD A,A
JR NZ,zpn_{s}
INC (HL)
LD H,0x18
LD (HL),E
{ex()}
'''
    return f'''zrow_b_{s}:
LD A,H
OR A
JR NZ,zrow_bs_{s}
OR D
{ex('Z')}
LD A,L
SUB D
JR C,zrb1_{s}
LD E,A
LD A,L
ADD A,D
JP C,zput_{s}
LD H,0x0F
LD L,{R}
LD A,(HL)
CP E
JR NC,zrb_f1_{s}
LD H,HIGH({_NDR})
LD A,E
ADD A,D
ADD A,D
DEC A
CP (HL)
JR NC,zrb_r2_{s}
LD H,0x0E
LD A,(HL)
ADD A,A
JR NZ,zrb_g_{s}
SET 1,(HL)
LD H,0x18
LD (HL),E
INC H
LD A,E
ADD A,D
ADD A,D
LD (HL),A
{ex()}
zrb_f1_{s}:
LD A,E
ADD A,D
ADD A,D
LD E,A
LD H,0x0E
LD A,(HL)
XOR 0x80
LD (HL),A
JP zput_{s}
zrb_r2_{s}:
LD A,(HL)
CP E
{ex('C')}
JP zins_{s}
zrb_g_{s}:
CALL zpnc
LD A,E
ADD A,D
ADD A,D
LD E,A
JP zins_{s}
zrb1_{s}:
LD A,L
ADD A,D
JP C,zflip_{s}
LD E,A
LD H,0x0E
LD L,{R}
LD A,(HL)
XOR 0x80
LD (HL),A
JP zput_{s}
zrow_bs_{s}:
LD A,H
INC A
JR NZ,zbs0_{s}
LD A,L
ADD A,D
{ex('NC')}
LD E,A
LD H,0x0E
LD L,{R}
LD A,(HL)
XOR 0x80
LD (HL),A
JP zput_{s}
zbs0_{s}:
CP 2
{ex('NZ')}
LD A,L
SUB D
{ex('NC')}
LD E,A
JP zput_{s}
zrlx_{s}:
CP E
{ex('C')}
JP zflip_{s}
zrow_l_{s}:
LD A,L
SUB D
LD E,A
SBC A,A
ADD A,H
JR NZ,zrow_x_{s}
{body('l')}zrow_r_{s}:
LD A,L
ADD A,D
LD E,A
ADC A,H
SUB E
JR NZ,zrow_x_{s}
{body('r')}zput_{s}:
{body('p')}zins_{s}:
LD H,0x0E
LD L,{R}
LD A,(HL)
ADD A,A
JR NZ,zpn_{s}
INC (HL)
LD H,0x18
LD (HL),E
{ex()}
zrow_x_{s}:
{ex('P')}
zflip_{s}:
LD H,0x0E
LD L,{R}
LD A,(HL)
XOR 0x80
LD (HL),A
{ex()}
{zpn('_'+s,ex(),ex('NC'))}'''
_ROWCODE=_rowside('d','C','zkU')+_rowside('u','B','zkE')+_zpn('c','RET','RET NC')
_ROWS=f'''LD A,(zcver)
zcv:
CP 0
JR NZ,zcmiss
LD A,(0x84)
INC A
zcm:
CP 0
JR NZ,zcmiss
LD A,(zmvf)
OR A
JP NZ,ztr
LD HL,(0x1133)
zck1:
LD DE,0
OR A
SBC HL,DE
JR NZ,zcmiss
LD HL,(0x0A)
zck2:
LD DE,0
SBC HL,DE
JR NZ,zcmiss
LD HL,(0x0C)
zck3:
LD DE,0
SBC HL,DE
JR NZ,zcmiss
LD HL,(LB6_80BB)
zck4:
LD DE,0
SBC HL,DE
JR NZ,zcmiss
LD HL,(LB6_80BD)
zck5:
LD DE,0
SBC HL,DE
JR NZ,zcmiss
LD A,(LB6_80BF)
zck6:
CP 0
JR NZ,zcmiss
LD A,(0x84)
LD (zcm+1),A
XOR A
LD D,A
LD B,A
RET
zcver:
DB 0
zmvf:
DB 0
zcmiss:
XOR A
LD (zmvf),A
LD A,(zcver)
LD (zcv+1),A
LD A,(0x84)
LD (zcm+1),A
LD HL,(0x1133)
LD (zck1+1),HL
LD HL,(0x0A)
LD (zck2+1),HL
LD HL,(0x0C)
LD (zck3+1),HL
LD HL,(LB6_80BB)
LD (zck4+1),HL
LD HL,(LB6_80BD)
LD (zck5+1),HL
LD A,(LB6_80BF)
LD (zck6+1),A
LD A,LOW({_PCB})
LD (zrpi+2),A
LD A,({_PC_N})
LD (zrn),A
LD B,A
LD HL,zlt
OR A
JR Z,zt9
LD IX,{_PCB}
LD DE,24
zt1:
DEC B
JR NZ,zt1b
LD A,(vzlast)
OR A
JR Z,zt1b
LD IX,LB7_B581
zt1b:
INC B
BIT 0,(IX+22)
JR Z,zt2
LD A,(IX+20)
LD (HL),A
INC L
zt2:
BIT 0,(IX+23)
JR Z,zt3
LD A,(IX+21)
LD (HL),A
INC L
zt3:
ADD IX,DE
DJNZ zt1
zt9:
LD A,L
SUB zlt
LD (zltn),A
LD A,({_PC_INV})
RRCA
AND 0x80
LD C,A
LD A,(0x1133)
LD E,A
zf1:
LD D,255
LD A,(zltn)
OR A
JR Z,zf4
LD B,A
LD HL,zlt
zf2:
LD A,(HL)
CP E
JR Z,zf3
JR C,zf3
CP D
JR NC,zf3a
LD D,A
JR zf3a
zf3:
LD (HL),255
LD A,C
XOR 0x80
LD C,A
zf3a:
INC L
DJNZ zf2
zf4:
LD A,(0x1134)
INC A
CP D
JR C,zf5
LD A,D
zf5:
SUB E
LD D,A
LD H,0x0E
LD L,E
CPL
ADD A,A
AND 30
LD (zfrm+1),A
LD A,C
zfrm:
JR zf6
zf6:
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
zf7:
LD A,D
RRCA
RRCA
RRCA
RRCA
AND 15
JR Z,zf9
LD B,A
LD A,C
zf8:
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
DJNZ zf8
zf9:
LD E,L
LD A,(0x1134)
CP L
JP NC,zf1
zrec:
LD A,(zrn)
OR A
JP NZ,zrec1
LD D,A
LD B,A
RET
zrf1:
LD (zkdj+1),A
LD A,H
LD (zkuj+1),A
LD A,(IX+22)
LD (zxm0+1),A
LD (zxm4+1),A
LD L,A
LD A,(IX+23)
LD (zxm1+1),A
LD (zxm5+1),A
XOR L
LD L,A
LD A,(IX+19)
LD (zbdv+1),A
XOR L
LD (zbuv+1),A
LD A,(IX+20)
CALL zkd
LD (tk),A
LD A,(IX+21)
CALL zkd
LD (tk+1),A
LD A,(0x1133)
CALL zkd
LD (tk+2),A
LD B,A
LD A,(IX+20)
CALL zku
LD (tk+4),A
LD A,(IX+21)
CALL zku
LD (tk+5),A
LD A,(0x1134)
INC A
CALL zku
OR A
JR NZ,zr2
INC A
zr2:
LD (tk+6),A
LD C,A
LD A,0x40
LD (zolu+1),A
LD (zold+1),A
XOR A
LD (zpast),A
LD (zK),A
LD A,(0x1134)
INC A
CALL zkd
CP B
JR NC,zim1
LD A,B
zim1:
LD (tk+3),A
LD A,(0x1133)
CALL zku
CP C
JR NC,zim2
LD A,C
zim2:
JP zrqa
zrfs:
LD E,L
LD D,H
INC HL
INC HL
LD (zkuy+1),HL
XOR A
SUB E
LD L,A
SBC A,A
SUB D
LD H,A
LD (zkdy+1),HL
LD A,zkdg-zkdj-2
LD H,zkug-zkuj-2
JP zrf1
zrec1:
DEC A
LD (zrn),A
JR NZ,zrpi
LD A,(vzlast)
OR A
JR Z,zrpi
LD IX,LB7_B581
JR zrpj
zrpi:
LD IX,{_PCB}
LD A,(zrpi+2)
ADD A,24
LD (zrpi+2),A
zrpj:
LD A,(IX+20)
LD L,(IX+21)
CP L
JR C,zr1
LD H,A
LD A,L
LD L,H
zr1:
LD (zlo),A
LD A,L
LD (zhi),A
LD L,(IX+17)
LD H,(IX+18)
LD A,L
LD (zyv+1),A
LD A,H
OR A
JR NZ,zrfs
LD A,L
CP 254
JR NC,zrfs
LD E,A
LD (zkdj+3),A
INC A
LD L,A
INC A
LD (zkuj+4),A
XOR A
LD (zkdj+1),A
LD (zkuj+1),A
LD A,(IX+22)
LD (zxm0+1),A
LD (zxm4+1),A
LD H,A
LD A,(IX+23)
LD (zxm1+1),A
LD (zxm5+1),A
XOR H
LD H,A
LD A,(IX+19)
LD (zbdv+1),A
XOR H
LD (zbuv+1),A
LD A,(IX+20)
SUB E
JR NC,zrq1
XOR A
zrq1:
LD (tk),A
LD A,(IX+21)
SUB E
JR NC,zrq2
XOR A
zrq2:
LD (tk+1),A
LD A,(0x1133)
SUB E
JR NC,zrq3
XOR A
zrq3:
LD (tk+2),A
LD B,A
LD A,L
SUB (IX+20)
JR NC,zrq4
XOR A
zrq4:
LD (tk+4),A
LD A,L
SUB (IX+21)
JR NC,zrq5
XOR A
zrq5:
LD (tk+5),A
LD A,(0x1134)
INC A
LD H,A
LD A,E
SUB H
JR NC,zrq6
XOR A
zrq6:
INC A
LD (tk+6),A
LD C,A
LD A,0x40
LD (zolu+1),A
LD (zold+1),A
XOR A
LD (zpast),A
LD (zK),A
LD A,(0x1134)
INC A
SUB E
JR C,zrq7
CP B
JR NC,zrq8
zrq7:
LD A,B
zrq8:
LD (tk+3),A
LD A,(0x1133)
LD H,A
LD A,L
SUB H
JR C,zrq9
CP C
JR NC,zrqa
zrq9:
LD A,C
zrqa:
LD (tk+7),A
LD L,(IX+0)
LD H,(IX+1)
LD (zal+1),HL
LD L,(IX+2)
LD H,(IX+3)
LD (zah+1),HL
LD L,(IX+15)
LD H,(IX+16)
LD (zChi+1),HL
LD (zchw),HL
LD (zcu+1),HL
ADD HL,HL
LD (z2C0+1),HL
LD A,(IX+12)
LD (zs_s+1),A
LD D,A
OR A
JR NZ,zr3
LD A,zkb-zkbj-2
LD (zkbj+1),A
EXX
LD A,(IX+11)
SRL A
LD (zE3+1),A
LD A,(IX+10)
RRA
LD B,A
LD A,(IX+9)
RRA
LD C,A
EXX
JR zr4
zr3:
LD A,zkb1-zkbj-2
LD (zkbj+1),A
EXX
LD A,(IX+14)
SRL A
LD D,A
LD A,(IX+13)
RRA
LD E,A
LD A,(IX+11)
SRL A
LD H,A
LD A,(IX+10)
RRA
LD L,A
LD A,(IX+9)
RRA
SUB 0x20
LD C,A
SBC HL,DE
LD A,H
LD (zE3+1),A
LD B,L
EXX
CALL C,zdrop
zr4:
LD A,(IX+7)
LD (zK3+1),A
LD C,A
SRL A
LD (zD3+1),A
EXX
LD A,(IX+6)
LD D,A
RRA
LD H,A
LD A,(IX+5)
LD E,A
RRA
LD L,A
LD A,(IX+4)
LD (zK0+1),A
LD (zK0b+1),A
RRA
LD IXL,A
EXX
EX AF,AF'
LD IY,0
LD A,C
LD B,0
LD DE,zk_dl
LD HL,0x9579
OR A
LD A,0xD9
JR Z,zr6
LD DE,zk_dl2
LD HL,zkE2
LD A,0xC3
zr6:
LD (zkE),A
LD (zkE+1),HL
LD (zkret+1),DE
LD HL,(zah+1)
LD A,H
AND L
INC A
LD A,0xD2
LD DE,zkCvd
JR Z,zr8
LD A,H
OR L
LD A,0xDA
LD DE,zkCvi
JR Z,zr8
LD A,0xC3
LD DE,zkCg
zr8:
LD (zfp+1),A
LD (zfq+1),DE
zr9:
LD HL,(zal+1)
LD A,L
OR A
JR NZ,zrA
LD A,H
AND 1
JR NZ,zrA
LD HL,zkCB
JR zrB
zrA:
LD HL,(z2C0+1)
INC HL
LD (z2C0+1),HL
LD HL,zkF
zrB:
LD A,0xC3
LD (zCj),A
LD (zCj+1),HL
zseg:
LD A,(zK)
LD E,A
LD HL,tk+3
CP (HL)
JR C,zg1
LD L,tk+7
CP (HL)
JP NC,zrec
zg1:
INC E
zbdv:
LD D,0
LD L,tk
LD A,(HL)
LD C,A
CP E
JR NC,zxn0
LD C,255
LD A,D
zxm0:
XOR 0
LD D,A
zxn0:
INC L
LD A,(HL)
CP E
JR NC,zxc1
LD A,D
zxm1:
XOR 0
LD D,A
JR zxn1
zxc2:
CP C
JR NC,zxn2
LD C,A
JR zxn2
zxt3:
LD A,D
XOR 0x80
LD D,A
JR zxn3
zxc4:
CP C
JR NC,zxn4
LD C,A
JR zxn4
zxc5:
CP C
JR NC,zxn5
LD C,A
JR zxn5
zxc6:
CP C
JR NC,zxn6
LD C,A
JR zxn6
zxt7:
LD A,D
XOR 0x80
LD D,A
JR zxn7
zxc1:
CP C
JR NC,zxn1
LD C,A
zxn1:
INC L
LD A,(HL)
CP E
JR NC,zxc2
LD A,D
XOR 0x80
LD D,A
zxn2:
INC L
LD A,(HL)
CP E
JR C,zxt3
CP C
JR NC,zxn3
LD C,A
zxn3:
INC L
LD B,D
zbuv:
LD D,0
LD A,(HL)
CP E
JR NC,zxc4
LD A,D
zxm4:
XOR 0
LD D,A
zxn4:
INC L
LD A,(HL)
CP E
JR NC,zxc5
LD A,D
zxm5:
XOR 0
LD D,A
zxn5:
INC L
LD A,(HL)
CP E
JR NC,zxc6
LD A,D
XOR 0x80
LD D,A
zxn6:
INC L
LD A,(HL)
CP E
JR C,zxt7
CP C
JR NC,zxn7
LD C,A
zxn7:
DEC E
LD A,C
LD (zkev+1),A
SUB E
LD IXH,A
zyv:
LD A,0
LD L,A
ADD A,E
LD C,A
LD A,L
SUB E
LD E,B
LD B,A
LD A,D
zolu:
CP 0x40
JR Z,zxe
LD (zolu+1),A
ADD A,A
JR NC,zxiu
AND 6
LD HL,zrow_b_u
JR Z,zxsu
CP 6
JR Z,zxiu
LD HL,zrow_r_u
CP 2
JR Z,zxsu
LD HL,zrow_l_u
zxsu:
LD (zkUr+1),HL
JR zxe
zxid:
LD HL,zkU
LD (zkDr+1),HL
JR zk_ent
zxiu:
LD HL,zkE
LD (zkUr+1),HL
zxe:
LD A,E
zold:
CP 0x40
JR Z,zk_ent
LD (zold+1),A
LD D,A
ADD A,A
JR NC,zxid
AND 6
LD HL,zrow_b_d
JR Z,zxsd
CP 6
JR Z,zxid
LD HL,zrow_r_d
CP 2
JR Z,zxsd
LD HL,zrow_l_d
zxsd:
LD (zkDr+1),HL
zk_ent:
zs_s:
LD D,0
zk_top:
zChi:
LD HL,0
zkDr:
JP zrow_b_d
zkU:
zcu:
LD HL,0
zkUr:
JP zrow_b_u
zkE:
EXX
LD A,C
SUB L
LD C,A
LD A,B
SBC A,H
LD B,A
zkbj:
JR C,zkb
zk_dl:
EX AF,AF'
zK0:
ADD A,0
ADC HL,DE
JR C,zkcT
EX AF,AF'
zkX:
EXX
zkC:
LD A,D
zal:
LD DE,0
ADD IY,DE
LD D,A
zCj:
JP zkCg
zkCe:
INC C
DEC B
DEC IXH
JP NZ,zk_top
LD A,D
LD (zs_s+1),A
zkev:
LD A,0
JP zseg+3
zkcT:
JP zkc
zkE2:
EXX
LD A,C
SUB L
LD C,A
LD A,B
SBC A,H
LD B,A
zE3:
LD A,0
zD3:
SBC A,0
LD (zE3+1),A
JP C,zslow
zk_dl2:
LD A,IXL
zK0b:
ADD A,0
LD IXL,A
ADC HL,DE
LD A,(zD3+1)
zK3:
ADC A,0
LD (zD3+1),A
JP NC,zkX
zsat:
LD HL,0xFFFF
LD A,H
LD IXL,A
LD (zD3+1),A
JP zkX
zkb0:
EXX
JR zkb4
zkb:
LD A,(zE3+1)
OR A
JR Z,zkb0
DEC A
LD (zE3+1),A
JP zk_dl
zkb1:
LD A,B
EXX
LD E,D
zkb2:
DEC D
JR Z,zkb4r
ADD A,D
JR NC,zkb2
EXX
LD B,A
JP zk_dl
zkb4r:
LD D,E
zkb4:
LD A,0xFF
LD (zE3+1),A
EXX
zslow:
EXX
LD A,D
OR A
JR Z,zsl2
CALL zdrop
JR C,zsl2
EXX
zkret:
JP zk_dl
zkc:
LD IXL,A
LD A,1
LD (zD3+1),A
PUSH HL
LD A,0xC3
LD (zkE),A
LD HL,zkE2
LD (zkE+1),HL
LD HL,zk_dl2
LD (zkret+1),HL
POP HL
JP zkX
zkF:
PUSH AF
LD HL,(zChi+1)
LD DE,(zah+1)
ADC HL,DE
INC HL
LD (zChi+1),HL
EX DE,HL
LD HL,(z2C0+1)
OR A
SBC HL,DE
LD (zcu+1),HL
zfp:
LD A,0
LD (zCj),A
zfq:
LD HL,0
LD (zCj+1),HL
POP AF
LD D,A
JP zkCe
zkCB:
PUSH AF
LD HL,(zchw)
LD DE,(zah+1)
ADC HL,DE
LD (zchw),HL
EX DE,HL
LD HL,(z2C0+1)
OR A
SBC HL,DE
LD (zcu+1),HL
EX DE,HL
LD A,IYH
OR IYL
JR Z,zkCB1
INC HL
zkCB1:
LD (zChi+1),HL
POP AF
LD D,A
JP zkCe
zchw:
DW 0
zsl2:
LD A,0x80
LD (zpast),A
XOR A
LD (zs_s+1),A
LD A,0xC3
LD (zkE),A
LD HL,zkC
LD (zkE+1),HL
LD A,(0x1134)
INC A
LD HL,zhi
CP (HL)
JR C,zlh0
LD A,(HL)
zlh0:
CALL zkd
LD HL,tk+2
CP (HL)
JR NC,zlh1
LD A,(HL)
zlh1:
INC L
LD (HL),A
LD A,(0x1133)
LD HL,zlo
CP (HL)
JR NC,zlh2
LD A,(HL)
zlh2:
CALL zku
LD HL,tk+6
CP (HL)
JR NC,zlh3
LD A,(HL)
zlh3:
LD (tk+7),A
LD A,IXH
DEC A
LD E,A
LD A,(zkev+1)
SUB E
LD (zkev+1),A
LD A,1
LD IXH,A
LD D,0
JP zkC
zkCg:
LD HL,(zChi+1)
zah:
LD DE,0
ADC HL,DE
LD (zChi+1),HL
EX DE,HL
z2C0:
LD HL,0
OR A
SBC HL,DE
LD (zcu+1),HL
LD D,A
JP zkCe
; |a| < 1: the centres step by one pixel (zfp/zfq: JP C,zkCvi for a >= 0, JP NC,zkCvd for a < 0); full 16-bit
; pointers (LD HL / INC HL), so zChi and zcu may sit anywhere (the old same-page assertion broke with layout shifts)
zkCvi:
LD HL,zChi+1
INC (HL)
JR Z,zkCvic
zkCvir:
LD HL,zcu+1
LD A,(HL)
DEC (HL)
OR A
JP NZ,zkCe
INC HL
DEC (HL)
JP zkCe
zkCvic:
INC HL
INC (HL)
JR zkCvir
zkCvd:
LD HL,zChi+1
LD A,(HL)
DEC (HL)
OR A
JR Z,zkCvdc
zkCvdr:
LD HL,zcu+1
INC (HL)
JP NZ,zkCe
INC HL
INC (HL)
JP zkCe
zkCvdc:
INC HL
DEC (HL)
JR zkCvdr
zdrop:
EXX
LD A,B
EXX
LD L,A
LD A,(zE3+1)
LD H,A
LD E,D
LD D,0
zd1:
DEC E
JR Z,zd0
ADD HL,DE
JR NC,zd1
zd2:
LD A,E
LD D,E
LD (zs_s+1),A
LD A,H
LD (zE3+1),A
LD A,L
EXX
LD B,A
EXX
OR A
RET
zd0:
EXX
LD A,C
ADD A,0x20
LD C,A
EXX
ADC HL,DE
JR C,zd2z
SCF
RET
zd2z:
LD A,zkb0-zkbj-2
LD (zkbj+1),A
JR zd2
zkd:
zkdj:
JR zkdg
SUB 0
RET NC
XOR A
RET
zkdg:
LD L,A
LD H,0
zkdy:
LD DE,0
ADD HL,DE
LD A,H
OR A
JR NZ,zcl
LD A,L
RET
zku:
zkuj:
JR zkug
CPL
ADD A,0
RET C
XOR A
RET
zkug:
CPL
LD L,A
LD H,0xFF
zkuy:
LD DE,0
ADD HL,DE
LD A,H
OR A
JR NZ,zcl
LD A,L
RET
zcl:
ADD A,A
SBC A,A
CPL
RET
; ---- the records are last call's moved by (dx, dy) (PF_HOOK's pf_hold): when the disc's rows moved with them
; (same radius and window, the frame's centre moved by (dx, dy), |dy| < 64, this call's rows NDT..NDB inside last
; call's moved, both centres inside the window horizontally so no row is empty), this call's rows are last call's
; moved: R_NDN[r + dy] = R_NDN[r], R_NDXi[r + dy] = R_NDXi[r] + dx.  If the disc crosses the window's side in either
; frame, each row's moved crossings are clipped again to its new span (at or left of NDISCL: the colour flips;
; right of NDISCR: dropped); that is exact when no crossing last call clipped away can come back: dx > 0 needs
; last call's disc clear of CL, dx < 0 clear of CR.  A row with four boundaries then falls back to the full rows.
ztr:
XOR A
LD (zmvf),A
LD HL,(0x0A)
LD DE,(zck2+1)
SBC HL,DE
JP NZ,zcmiss
LD HL,(0x0C)
LD DE,(zck3+1)
SBC HL,DE
JP NZ,zcmiss
LD A,(zck6+1)
LD B,A
LD A,(LB6_80BF)
CP B
JP NZ,zcmiss
LD HL,(LB6_80BD)
LD DE,(zck5+1)
SBC HL,DE
LD DE,(LB7_BB10)
OR A
SBC HL,DE
JP NZ,zcmiss
LD A,E
ADD A,64
CP 128
JP NC,zcmiss
LD A,E
RLA
SBC A,A
CP D
JP NZ,zcmiss
LD A,(zck1+1)
LD L,A
LD H,0
ADD HL,DE
LD A,(0x1133)
SUB L
LD A,0
SBC A,H
JP NZ,zcmiss
LD A,(zck1+2)
LD L,A
LD H,0
ADD HL,DE
LD A,(0x1134)
LD C,A
LD A,L
SUB C
LD A,H
SBC A,0
JP NZ,zcmiss
LD HL,(LB6_80BB)
LD DE,(zck4+1)
OR A
SBC HL,DE
LD DE,(LB7_BB0E)
OR A
SBC HL,DE
JP NZ,zcmiss
CALL ztcen
JP C,zcmiss
LD A,(LB6_80BF)
LD B,A
LD HL,(LB6_80BB)
CALL ztlc
JP C,ztslow
LD HL,(LB6_80BB)
CALL ztrc
JP C,ztslow
LD HL,(zck4+1)
CALL ztlc
JP C,ztslow
LD HL,(zck4+1)
CALL ztrc
JP C,ztslow
CALL ztkeys
LD A,B
OR A
JP M,ztup
LD A,(0x1133)
LD H,A
LD A,(0x1134)
LD E,A
SUB B
LD L,A
LD A,E
SUB H
INC A
LD B,A
LD H,0x0E
LD D,H
ztd1:
LD A,(HL)
LD (DE),A
AND 0x7F
JR NZ,ztdb
ztdn:
DEC E
DEC L
DJNZ ztd1
XOR A
LD D,A
RET
ztdb:
LD H,0x18
LD D,H
EX AF,AF'
LD A,(HL)
ADD A,C
LD (DE),A
EX AF,AF'
DEC A
JR Z,ztdr
EX AF,AF'
INC H
INC D
LD A,(HL)
ADD A,C
LD (DE),A
EX AF,AF'
DEC A
JR Z,ztdr
EX AF,AF'
INC H
INC D
LD A,(HL)
ADD A,C
LD (DE),A
EX AF,AF'
DEC A
JR Z,ztdr
PUSH HL
PUSH DE
LD A,L
ADD A,0xC0
LD L,A
LD A,0x1A
ADC A,0
LD H,A
LD A,E
ADD A,0xC0
LD E,A
LD A,0x1A
ADC A,0
LD D,A
LD A,(HL)
ADD A,C
LD (DE),A
POP DE
POP HL
ztdr:
LD H,0x0E
LD D,H
DEC E
DEC L
DJNZ ztd1
XOR A
LD D,A
RET
ztup:
LD A,(0x1134)
LD H,A
LD A,(0x1133)
LD E,A
SUB B
LD L,A
LD A,H
SUB E
INC A
LD B,A
LD H,0x0E
LD D,H
ztu1:
LD A,(HL)
LD (DE),A
AND 0x7F
JR NZ,ztub
ztun:
INC E
INC L
DJNZ ztu1
XOR A
LD D,A
RET
ztub:
LD H,0x18
LD D,H
EX AF,AF'
LD A,(HL)
ADD A,C
LD (DE),A
EX AF,AF'
DEC A
JR Z,ztur
EX AF,AF'
INC H
INC D
LD A,(HL)
ADD A,C
LD (DE),A
EX AF,AF'
DEC A
JR Z,ztur
EX AF,AF'
INC H
INC D
LD A,(HL)
ADD A,C
LD (DE),A
EX AF,AF'
DEC A
JR Z,ztur
PUSH HL
PUSH DE
LD A,L
ADD A,0xC0
LD L,A
LD A,0x1A
ADC A,0
LD H,A
LD A,E
ADD A,0xC0
LD E,A
LD A,0x1A
ADC A,0
LD D,A
LD A,(HL)
ADD A,C
LD (DE),A
POP DE
POP HL
ztur:
LD H,0x0E
LD D,H
INC E
INC L
DJNZ ztu1
XOR A
LD D,A
RET
ztslow:
LD A,D
OR E
JR Z,zts2
BIT 7,D
JR NZ,zts1
LD HL,(zck4+1)
CALL ztlc
JP C,zcmiss
JR zts2
zts1:
LD HL,(zck4+1)
CALL ztrc
JP C,zcmiss
zts2:
CALL ztkeys
LD A,0
LD H,zqdnd-zqwd-2
LD L,zqdnu-zqwu-2
BIT 7,D
JR Z,zts3
LD A,0x3F
LD H,zqfld-zqwd-2
LD L,zqflu-zqwu-2
zts3:
LD (zqc1d),A
LD (zqc2d),A
LD (zqc1u),A
LD (zqc2u),A
LD A,H
LD (zqwd+1),A
LD A,L
LD (zqwu+1),A
LD A,B
OR A
JP M,zqup
LD A,(0x1133)
LD H,A
LD A,(0x1134)
LD E,A
SUB B
LD L,A
LD A,E
SUB H
INC A
LD B,A
zqd1:
LD H,0x0E
LD D,H
LD A,(HL)
AND 0x7F
JR Z,zqcpd
CP 4
JP NC,zqab
LD IXH,A
LD D,L
LD L,E
LD H,HIGH({_NDR})
LD A,(HL)
LD IXL,A
LD H,0x0F
LD A,(HL)
LD IYH,A
LD L,D
LD H,0x0E
LD A,(HL)
AND 0x80
LD IYL,A
LD H,0x18
LD D,H
zqfd:
LD A,(HL)
ADD A,C
zqc1d:
NOP
JR C,zqwd
CP IYH
JR Z,zqfld
JR NC,zqk1d
zqfld:
LD A,IYL
XOR 0x80
LD IYL,A
INC H
DEC IXH
JR NZ,zqfd
JR zqdnd
zqwd:
JR zqfld
zqkd:
LD A,(HL)
ADD A,C
zqc2d:
NOP
JR C,zqdnd
zqk1d:
CP IXL
JR Z,zqkkd
JR NC,zqdnd
zqkkd:
LD (DE),A
INC D
INC IYL
INC H
DEC IXH
JR NZ,zqkd
zqdnd:
LD A,IYL
LD H,0x0E
LD D,H
LD (DE),A
JR zqnxd
zqcpd:
LD A,(HL)
LD (DE),A
zqnxd:
DEC E
DEC L
DJNZ zqd1
XOR A
LD D,A
RET
zqup:
LD A,(0x1134)
LD H,A
LD A,(0x1133)
LD E,A
SUB B
LD L,A
LD A,H
SUB E
INC A
LD B,A
zqu1:
LD H,0x0E
LD D,H
LD A,(HL)
AND 0x7F
JR Z,zqcpu
CP 4
JP NC,zqab
LD IXH,A
LD D,L
LD L,E
LD H,HIGH({_NDR})
LD A,(HL)
LD IXL,A
LD H,0x0F
LD A,(HL)
LD IYH,A
LD L,D
LD H,0x0E
LD A,(HL)
AND 0x80
LD IYL,A
LD H,0x18
LD D,H
zqfu:
LD A,(HL)
ADD A,C
zqc1u:
NOP
JR C,zqwu
CP IYH
JR Z,zqflu
JR NC,zqk1u
zqflu:
LD A,IYL
XOR 0x80
LD IYL,A
INC H
DEC IXH
JR NZ,zqfu
JR zqdnu
zqwu:
JR zqflu
zqku:
LD A,(HL)
ADD A,C
zqc2u:
NOP
JR C,zqdnu
zqk1u:
CP IXL
JR Z,zqkku
JR NC,zqdnu
zqkku:
LD (DE),A
INC D
INC IYL
INC H
DEC IXH
JR NZ,zqku
zqdnu:
LD A,IYL
LD H,0x0E
LD D,H
LD (DE),A
JR zqnxu
zqcpu:
LD A,(HL)
LD (DE),A
zqnxu:
INC E
INC L
DJNZ zqu1
XOR A
LD D,A
RET
zqab:
JP zcmiss
; the keys noted; C = dx, B = dy
ztkeys:
LD HL,(0x1133)
LD (zck1+1),HL
LD HL,(LB6_80BB)
LD (zck4+1),HL
LD HL,(LB6_80BD)
LD (zck5+1),HL
LD A,(0x84)
LD (zcm+1),A
LD A,(LB7_BB0E)
LD C,A
LD A,(LB7_BB10)
LD B,A
RET
; dx's high byte (D) 0 or -1: NC.  (The centres need not be inside the window, nor on the screen: when the disc
; crosses the window's side the slow path clips each moved row again, and a row empty in the new frame (R = 0,
; L = 255) flips every crossing, as the full rows do; one empty in last call's frame stays empty, as the disc
; moves away from the window then.  A moved crossing is x + dx with its carry (dx -256..255): exact)
ztcen:
LD A,D
INC A
CP 2
CCF
RET
; the disc (centre x HL, 16-bit signed, radius B) clear of CL (ztlc: x - r >= CL) or of CR (ztrc: x + r <= CR): NC
ztlc:
LD A,L
SUB B
LD L,A
LD A,H
SBC A,0
OR A
JP M,ztlc1
RET NZ
LD A,L
LD HL,0x0A
CP (HL)
RET
ztlc1:
SCF
RET
ztrc:
LD A,L
ADD A,B
LD C,A
LD A,H
ADC A,0
OR A
RET M
SCF
RET NZ
LD A,(0x0B)
CP C
RET
{_ROWCODE}
ASSERT HIGH({_PCB})==HIGH({_PCB}+48) && zkb-zkbj-2<128 && zkb1-zkbj-2<128 && zkb0-zkbj-2<128 && zkdg-zkdj-2<128 && zkug-zkuj-2<128'''
def _pfx(t):
    # the override's labels get a private prefix (z-names are shared with rt.asm)
    import re as _re
    t=_re.sub(r'\b('+'|'.join(_Z)+r')\b',lambda m:str(_Z[m[1]]),t)
    ns=set(_re.findall(r'^(z\w+):',t,_re.M))
    return _re.sub(r'\b('+'|'.join(sorted(ns,key=len,reverse=True))+r')\b',lambda m:'pz_'+m[1],t)
# (Grind6 rows) f_discs' planet path: PC_ROWS then R_DISCROWS (carry clear) in one far call (both are in this
# block's segment when kzpart keeps them together; @C/@J are plain CALL/JP then)
_ROWS+='''
rwsrd:
@C LB7_AEF2
OR A
@J  LB5d_8019'''
# ---- PC_ROWS' cache (the plain hit, and ztr's moved rows) assumes the spans of the call it reuses were the disc's
# as fdk_build makes them.  f_discspans keeps R_NDISCL/R as they are when its key matches, as the BBC does, even after
# f_discs with no disc (gzds9: R_DISCROWS empties all the old rows) or f_disc2 (gzd29: the old second disc's rows)
# have emptied some of them; the BBC's PC_ROWS then makes the rows from those spans (empty rows: every crossing flips
# the colour), and so must we, and a later ztr must not move them (s00030 iter 1403: in-system jump, rows kept empty
# for three frames, then moved by 7: the port drew the planet's colour B on ten wrong rows).  Those two call rwsarm
# (once: zrwst), which points PC_ROWS' entry at rwsstub: every call makes its rows in full until one whose spans are
# whole for certain: F_DROK clear (f_discspans built them this frame: fdk_mv); then the entry is put back.  Nothing on
# the usual path.  (A scan of NDT..NDB for empty rows, to end it at a kept frame too, cost nothing at run time but
# its 40 bytes moved kzpart's layout: +58 NOPs/iter.)
_ROWS+=f'''
rwsarm:
LD A,1
LD (zrwst),A
LD HL,LB7_AEF2
LD (HL),0xC3
INC HL
LD (HL),LOW(rwsstub)
INC HL
LD (HL),HIGH(rwsstub)
RET
rwsstub:
LD A,(0x1BBA)
OR A
JR NZ,rwss9
rwss_ok:
XOR A
LD (zrwst),A
LD HL,LB7_AEF2
LD (HL),0x3A
INC HL
LD (HL),LOW(zcver)
INC HL
LD (HL),HIGH(zcver)
rwss9:
JP zcmiss'''
O('B7',0xAEF2,0xB522,_pfx(_ROWS))

# ---- pm_fdiv16, pm_fdiv, pm_mul16, pm_sq16, pm_mul8: exact, register arithmetic; same results in pm_p / A / pm_m8
refs['B7'].add(0xB54E); refs['B7'].add(0xB566); refs['M'].add(0x7000)
def _divsteps():
    # q = floor(U' 2^11 / V'), 12 steps, unrolled, NON-restoring: BC = -V', DE = V', A cleared, quotient bits by RLA
    # (the top 4 are parked in the zvtq operand after step 3).  Two chains: P (HL = R >= 0; step adds BC, carry = q)
    # and N (HL = R + 2^16 with -V' <= R < 0; step adds DE, carry = q when the shift's carry was set).  After a shift
    # the carry is the 17th bit: in P it means R >= 2^16 > V' (side chain Pb: q=1); in N its absence means
    # R < -2^16 (side chain Nb: q=0, and the ADD HL,DE then always carries, so ADD A,A not RLA).  P's q=0 jumps to
    # N's RLA (carry 0), N's q=1 to P's RLA (carry 1).  Steps 1-5 and 6-10 are two blocks so every JR is in range.
    st=lambda i:['LD (zvtq+1),A'] if i==3 else []
    P={};N={};Pb={};Nb={}
    for i in range(1,11):
        P[i]=[f'zvp{i}:','ADD HL,BC',f'JR NC,zvnr{i}',f'zvpr{i}:','RLA']+st(i)+['ADD HL,HL']
        N[i]=[f'zvn{i}:','ADD HL,DE',f'JR C,zvpr{i}',f'zvnr{i}:','RLA']+st(i)+['ADD HL,HL']
        Pb[i]=[f'zvpb{i}:','ADD HL,BC','SCF','RLA']+st(i)+['ADD HL,HL']
        Nb[i]=[f'zvnb{i}:','ADD HL,DE','ADD A,A']+st(i)+['ADD HL,HL']
    t=['XOR A','SUB E','LD C,A','SBC A,A','SUB D','LD B,A','XOR A','ADD HL,BC','JR C,zvpr0','zvnr0:','RLA','ADD HL,HL']
    for i in range(1,6): t+=[f'JR NC,zvnb{i}']+N[i]
    t+=['JP C,zvn6','JP zvnb6']
    for i in range(1,6): t+=Nb[i]+([f'JR C,zvn{i+1}'] if i<5 else ['JP C,zvn6','JP zvnb6'])
    for i in range(1,6): t+=Pb[i]+[f'JR NC,zvp{i+1}']
    t+=['JR zvpb6','zvpr0:','RLA','ADD HL,HL']
    for i in range(1,11): t+=[f'JR C,zvpb{i}']+P[i]
    t+=['JR C,zvf','zvp11:','ADD HL,BC','JR zvf']
    for i in range(6,11): t+=Pb[i]+[f'JR NC,zvp{i+1}']
    t+=['JR zvf']
    for i in range(6,11): t+=Nb[i]+[f'JR C,zvn{i+1}']
    t+=['JR zvf']
    for i in range(6,11): t+=N[i]+[f'JR NC,zvnb{i+1}' if i<10 else 'JR NC,zvf']
    t+=['zvn11:','ADD HL,DE','zvf:','RLA']
    return '\n'.join(t)
_MATH=f'''CALL LB7_AA8D
zfclamp:
LD A,D
OR E
JR NZ,zfnz
LD A,L
LD C,H
RET
zfnz:
LD A,255
LD C,A
RET
zfbig:
LD A,E
LD B,(HL)
DEC L
LD D,(HL)
DEC L
LD E,(HL)
LD L,A
LD C,(HL)
DEC L
LD A,(HL)
DEC L
LD L,(HL)
LD H,A
JR zfa
LB7_AA8D:
LD A,C
ADD A,LOW(LB7_B54E+3)
LD L,A
LD A,E
ADD A,LOW(LB7_B54E+3)
LD E,A
LD H,HIGH(LB7_B54E+3)
LD D,H
LD A,(DE)
OR (HL)
JR NZ,zfbig
LD A,E
DEC L
LD B,(HL)
DEC L
LD D,(HL)
DEC L
LD E,(HL)
LD L,A
DEC L
LD C,(HL)
DEC L
LD A,(HL)
DEC L
LD L,(HL)
LD H,A
zfa:
LD A,C
CALL zfnormv
EX DE,HL
LD E,D
LD D,A
LD A,B
LD B,C
zfuu:
CALL zfnorm
zfrn:
LD L,H
LD H,A
LD A,B
ADD A,5
SUB C
LD (zfeu2+1),A
{_divsteps().replace('LD (zvtq+1),A',"EX AF,AF'")}
LD L,A
EX AF,AF'
LD H,A
LD B,0
zfeu2:
LD A,0
CP 8
JR NC,zfhi
XOR 7
ADD A,A
LD (zfsl+1),A
XOR A
zfsl:
JR zfsk
zfsk:
ADD HL,HL
ADC A,A
ADD HL,HL
ADC A,A
ADD HL,HL
ADC A,A
ADD HL,HL
ADC A,A
ADD HL,HL
ADC A,A
ADD HL,HL
ADC A,A
ADD HL,HL
ADC A,A
LD E,A
LD D,B
RET
zfhi:
LD D,B
OR A
JP M,zfr
LD E,A
AND 7
JR Z,zfb
XOR 7
ADD A,A
LD (zfsj+1),A
XOR A
zfsj:
JR zfsh
zfsh:
ADD HL,HL
ADC A,A
ADD HL,HL
ADC A,A
ADD HL,HL
ADC A,A
ADD HL,HL
ADC A,A
ADD HL,HL
ADC A,A
ADD HL,HL
ADC A,A
ADD HL,HL
ADC A,A
LD D,A
zfb:
LD A,E
RRCA
RRCA
RRCA
AND 31
DEC A
JR Z,zfb1
DEC A
JR Z,zfb2
DEC A
JR NZ,zf_s0
LD A,H
OR D
JR NZ,zf_s0
LD D,L
LD E,A
LD H,A
LD L,A
RET
zfb2:
LD A,D
OR A
JR NZ,zf_s0
LD D,H
LD E,L
LD H,A
LD L,A
RET
zfb1:
LD E,H
LD H,L
LD L,0
RET
zfr:
NEG
CP 12
JR NC,zf_00
CP 8
JR C,zfr1
LD L,H
LD H,0
SUB 8
JR Z,zfr2
zfr1:
SRL H
RR L
DEC A
JR NZ,zfr1
zfr2:
LD D,B
LD E,B
RET
zf_0:
LD B,0
zf_00:
LD HL,0
LD D,H
LD E,H
RET
zf_s:
LD B,0
zf_s0:
LD HL,0xFFFF
LD D,H
LD E,L
RET
zf16s:
CALL zfdivs
JP zfclamp
zfdivs:
LD A,C
ADD A,LOW(LB7_B54E+3)
LD L,A
LD A,E
ADD A,LOW(LB7_B54E+3)
LD E,A
LD H,HIGH(LB7_B54E+3)
LD D,H
LD A,(DE)
OR (HL)
JR NZ,zfsbig
LD A,E
DEC L
LD B,(HL)
DEC L
LD D,(HL)
DEC L
LD E,(HL)
LD L,A
DEC L
LD C,(HL)
DEC L
LD A,(HL)
DEC L
LD L,(HL)
LD H,A
zfas:
LD A,C
CALL zfnormv
EX DE,HL
LD E,D
LD D,A
LD (pzv_vs),DE
LD A,C
LD (pzv_vs+3),A
LD A,B
LD B,C
JP zfuu
zfsbig:
LD A,E
LD B,(HL)
DEC L
LD D,(HL)
DEC L
LD E,(HL)
LD L,A
LD C,(HL)
DEC L
LD A,(HL)
DEC L
LD L,(HL)
LD H,A
JR zfas
zfdivr:
LD A,C
ADD A,LOW(LB7_B54E+3)
LD L,A
LD H,HIGH(LB7_B54E+3)
LD A,(LB7_B54E+19)
OR A
JR NZ,zfrb
OR (HL)
JR NZ,zfrg
DEC L
LD A,(HL)
DEC L
LD D,(HL)
DEC L
LD L,(HL)
LD H,D
LD DE,(pzv_vs)
LD BC,(pzv_vs+2)
JP zfuu
zfrb:
LD A,(HL)
DEC L
LD D,(HL)
DEC L
LD L,(HL)
LD H,D
LD DE,(pzv_vs)
LD BC,(pzv_vs+2)
JP zfuu
zfrg:
LD E,16
JP LB7_AA8D
zfdz:
POP HL
JP zf_0
zfnormv:
LD C,0
OR A
JR NZ,zfn2
LD A,H
LD H,L
LD L,0
LD C,8
OR A
JR NZ,zfn2
LD A,H
LD H,0
LD C,16
OR A
JR NZ,zfn2
LD C,64
RET
zfnorm:
LD C,0
OR A
JR NZ,zfn2
LD A,H
LD H,L
LD L,0
LD C,8
OR A
JR NZ,zfn2
LD A,H
LD H,0
LD C,16
OR A
JR Z,zfdz
zfn2:
RET M
INC C
ADD HL,HL
ADC A,A
RET M
INC C
ADD HL,HL
ADC A,A
RET M
INC C
ADD HL,HL
ADC A,A
RET M
INC C
ADD HL,HL
ADC A,A
RET M
INC C
ADD HL,HL
ADC A,A
RET M
INC C
ADD HL,HL
ADC A,A
RET M
INC C
ADD HL,HL
ADC A,A
RET
LB7_AC45:
LD A,IYL
LD C,A
LD A,IXL
LD B,A
SUB C
JR NC,zqp1
NEG
zqp1:
LD L,A
LD A,B
ADD A,C
LD E,A
LD A,HIGH(LM_7000)
LD H,A
ADC A,0
LD D,A
LD A,(DE)
SUB (HL)
LD B,A
INC H
INC H
INC D
INC D
LD A,(DE)
SBC A,(HL)
LD H,A
LD L,B
LD A,IYH
OR A
JR NZ,zqm1
LD A,IXH
OR A
JR NZ,zqmx
LD D,A
LD E,A
LD B,A
RET
zqm1:
LD C,A
LD A,IXH
OR A
JR NZ,zqm2
LD A,IXL
zqmx:
PUSH HL
LD B,A
SUB C
JR NC,zqp3
NEG
zqp3:
LD L,A
LD A,B
ADD A,C
LD E,A
LD A,HIGH(LM_7000)
LD H,A
ADC A,0
LD D,A
LD A,(DE)
SUB (HL)
LD B,A
INC H
INC H
INC D
INC D
LD A,(DE)
SBC A,(HL)
LD E,A
POP HL
LD A,H
ADD A,B
LD H,A
LD A,E
ADC A,0
LD E,A
LD D,0
LD B,D
RET
zqm2:
PUSH HL
LD B,A
SUB C
JR NC,zqp4
NEG
zqp4:
LD L,A
LD A,B
ADD A,C
LD E,A
LD A,HIGH(LM_7000)
LD H,A
ADC A,0
LD D,A
LD A,(DE)
SUB (HL)
LD (pzv_zs),A
INC H
INC H
INC D
INC D
LD A,(DE)
SBC A,(HL)
LD (pzv_zs+1),A
LD A,IXL
LD E,A
SUB C
JR NC,zqp5
NEG
zqp5:
LD L,A
LD A,E
ADD A,C
LD E,A
LD A,HIGH(LM_7000)
LD H,A
ADC A,0
LD D,A
LD A,(DE)
SUB (HL)
LD C,A
INC H
INC H
INC D
INC D
LD A,(DE)
SBC A,(HL)
LD D,A
LD E,C
LD A,IYL
LD C,A
SUB B
JR NC,zqp6
NEG
zqp6:
LD L,A
LD A,B
ADD A,C
LD C,A
LD A,HIGH(LM_7000)
LD H,A
ADC A,0
LD B,A
LD A,E
SUB (HL)
LD E,A
INC H
INC H
LD A,D
SBC A,(HL)
LD D,A
SBC A,A
LD L,A
LD A,(BC)
ADD A,E
LD E,A
INC B
INC B
LD A,(BC)
ADC A,D
LD D,A
LD A,L
ADC A,0
LD HL,(pzv_zs)
LD C,D
LD B,A
ADD HL,BC
LD A,E
EX DE,HL
POP HL
ADD A,H
LD H,A
JR NC,zqd
INC DE
zqd:
LD B,0
RET
LB7_AD29:
ASSERT (HIGH(LM_7000)&1)==0
LD BC,(0x10)
LD A,C
SUB B
JR NC,zqp9
NEG
zqp9:
LD L,A
LD A,B
ADD A,C
LD E,A
LD A,HIGH(LM_7000)
LD H,A
ADC A,0
LD D,A
LD A,(DE)
SUB (HL)
INC H
INC H
INC D
INC D
LD L,(HL)
LD H,A
LD A,(DE)
SBC A,L
LD D,A
LD E,H
LD L,C
LD H,HIGH(LM_7000)/2
ADD HL,HL
LD A,(HL)
LD IXL,A
INC H
INC H
LD C,(HL)
LD L,B
LD H,HIGH(LM_7000)/2
ADD HL,HL
LD B,(HL)
INC H
INC H
LD A,(HL)
EX DE,HL
ADD HL,HL
ADC A,0
ADD HL,BC
ADC A,0
LD E,H
LD D,A
LD H,L
LD A,IXL
LD L,A
LD B,0
RET
LB7_AD7C:
LD E,A
SUB C
JR NC,zqi1
NEG
zqi1:
LD L,A
LD A,E
ADD A,C
LD E,A
LD A,HIGH(LM_7000)
LD H,A
ADC A,0
LD D,A
LD A,(DE)
SUB (HL)
LD B,A
INC D
INC D
INC H
INC H
LD A,(DE)
SBC A,(HL)
LD H,A
LD L,B
LD B,0
LD D,B
RET'''
O('B7',0xAA87,0xADB5,'pz_fdiv16:\n'+_pfx(_MATH)+'\npzv_a32:\nDS 8\npzv_tw:\nDS 4\npzv_vs:\nDS 4\npzv_zs:\nDS 23')

# ---- the loops of pc_circ and pms_core
for _a in (0xB1AD,0xB581,0xB589,0xB575,0xB578,0xB579,0xB57A,0xB57B,0xB57E,0xB580,0xB54E,0xB550,0xB552,0xB554,0xB556,0xB558,0xB55E,0xB560,0xB562,0xB564,
           0xB22B,0xB5B1,0xB59B,0xB5A7,0xB5A9,0xB5AB,0xB56B,0xB523,0xB525,0xB527,0xB53D,0xB53F,0xB541,0xB543,0xB545,0xB547,0xB57D):
    if _a not in _PRIV: refs['B7'].add(_a)
_h=lambda a:_PRIV.get(a,f'LB7_{a:04X}')
_t=''
for _i in range(3):
    _t+=f"""LD HL,({_h(0xB5A7+2*_i)})
LD A,H
LD C,A
AND 0x7F
LD H,A
OR L
JR Z,zhl{_i}
LD A,0x80
zhl{_i}:
LD ({_h(0xB543+2*_i)}),A
AND C
LD ({_h(0xB53D+2*_i)}),A
SRL H
RR L
SRL H
RR L
LD ({_h(0xB523+2*_i)}),HL
LD A,H
OR L
OR E
LD E,A
"""
O('B7',0xA514,0xA553,_pfx('LD E,0\n'+_t+f'LD A,E\nLD ({_h(0xB56B)}),A'))
O('B7',0xA7A4,0xA7AE,f'LD HL,0x18\nLD DE,{_h(0xB589)}\nLD BC,4\n'+'LDI\n'*4+'\nLD D,B')
O('B7',0xA94B,0xA96F,f"""LD HL,({_h(0xB575)})
LD DE,({_h(0xB578)})
OR A
SBC HL,DE
LD ({_h(0xB57B)}),HL
LD A,({_h(0xB575+2)})
LD HL,{_h(0xB57A)}
SBC A,(HL)
LD ({_h(0xB57D)}),A
LD HL,({_h(0xB575)})
ADD HL,DE
LD ({_h(0xB57E)}),HL
LD A,({_h(0xB575+2)})
LD HL,{_h(0xB57A)}
ADC A,(HL)
LD ({_h(0xB580)}),A
LD D,0""")
refs['B7'].add(0xB575+2)
O('B7',0xAA05,0xAA1A,f"""LD A,({_PC_N})
LD L,A
INC A
LD ({_PC_N}),A
LD A,L
ADD A,A
ADD A,A
LD C,A
LD B,0
PUSH HL
LD HL,{_h(0xB5B1)}
ADD HL,BC
EX DE,HL
LD HL,{_h(0xB22B)}
LD BC,4
LDI
LDI
LDI
LDI
POP HL
LD H,B
LD DE,{_h(0xB59B)}
ADD HL,DE
LD E,(HL)
LD D,B
LD HL,{_PCB}
ADD HL,DE
EX DE,HL
LD HL,{_h(0xB581)}
LD BC,24
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LDI
LD D,B""")

# ---- pc_mul, pc_sq: operands straight to the multiplier; PF_HOOK's zero page save and restore by block
refs['B7'].add(0xB523); refs['B7'].add(0xB567)
# pc_mul/pc_sq arrive with the operands in registers: enter the multiplier past its reloads of them
_e,_tt=OV.get(('B7',0xAA87),(0,'LB7_AD29:\nASSERT (HIGH(LM_7000)&1)==0\nLD BC,(0x10)\n'))
_p2='LB7_AD29:\nASSERT (HIGH(LM_7000)&1)==0\nLD BC,(0x10)\n'
assert _tt.count(_p2)==1
if ('B7',0xAA87) in OV: OV[('B7',0xAA87)]=(_e,_tt.replace(_p2,_p2+'pc_abdfq:\n'))
_e,_tt=OV.get(('B7',0xAA87),(0,''))
_PCMULT=(f"""
LB7_AC31:
LD HL,{_h(0xB523)}
ADD HL,BC
LD C,(HL)
INC L
LD B,(HL)
LD (0x10),BC
LD A,E
ADD A,LOW({_h(0xB523)})
LD L,A
LD A,C
LD C,(HL)
INC L
LD B,(HL)
LD (0x14),BC
JP pc_aafdq
ASSERT HIGH({_h(0xB523)})==HIGH({_h(0xB523)}+0x15)
LB7_AD1F:
LD HL,{_h(0xB523)}
ADD HL,BC
LD C,(HL)
INC L
LD B,(HL)
LD (0x10),BC
JP pc_abdfq""")
# (pc_mul/pc_sq: their callers load the operands themselves and enter at pc_aafdq/pc_abdfq)
# (PF_HOOK's zero page save/restore: PF_HOOK is compiled from the new 6502, which saves only XC COL YC QQ17)

# ---- pct1: the two thresholds
for _a in (0xB56F,0xB597,0xB598,0xB595,0xB596,0xB57B,0xB57D,0xB57E,0xB580,0xB22B,0xB22D,0xB5A4):
    if _a not in _PRIV: refs['B7'].add(_a)
_t=''
for _i in range(2):
    _m,_n=_h(0xB597+_i),0xB57B+3*_i
    _t+=f"""LD A,({_h(0xB56F)})
CPL
LD HL,{_m}
AND (HL)
ADD A,0xFF
LD HL,({_h(_n)})
LD A,L
ADC A,0xFF
LD A,H
ADC A,1
LD L,A
LD A,({_h(_n+2)})
ADC A,0
LD H,A
SRA H
RR L
LD DE,({_h(0xB5A4)})
ADD HL,DE
LD ({_h(0xB22B+2*_i)}),HL
LD A,H
OR A
JP M,ztc0{_i}
JR NZ,ztc1{_i}
LD A,L
CP 193
JR C,ztc2{_i}
ztc1{_i}:
LD A,192
JR ztc2{_i}
ztc0{_i}:
XOR A
ztc2{_i}:
LD ({_h(0xB595+_i)}),A
LD A,({_h(0xB56F)})
LD HL,{_m}
XOR (HL)
LD ({_h(0xB56F)}),A
"""
O('B7',0xA96F,0xA9DD,_pfx(_t+'LD D,0'))

# ---- pms_core (with pms_bt, pms_stp and pp_neg, which only it used)
for _a in (0xB531,0xB532,0xB533,0xB534,0xB53D,0xB53F,0xB541,0xB543,0xB545,0xB549,0xB54A,0xB54B,0xB54C,0xB1AD,0xB1AF,0xB1B1,0xB1B3,0xB55A,0xB55C):
    if _a not in _PRIV: refs['B7'].add(_a)
def _stp(a): return f"LD HL,(0x18)\nLD ({_h(a)}),HL\nLD HL,(0x1A)\nLD ({_h(a+2)}),HL\n"
refs['B7'].add(0xB585); refs['B7'].add(0xB587)
_PMS='pz_pmscore:\n'+_pfx(f"""LD A,({_h(0xB53D)})
LD E,A
LD A,({_h(0xB53F)})
LD HL,{_h(0xB545)}
XOR (HL)
LD C,A
LD B,0
LD A,({_h(0xB541)})
OR A
JP P,zc1
INC B
LD A,({_h(0xB543)})
XOR E
LD E,A
LD A,(HL)
XOR C
LD C,A
zc1:
LD A,E
LD ({_h(0xB549)}),A
LD A,C
LD ({_h(0xB54A)}),A
LD A,B
LD ({_h(0xB54B)}),A
LD BC,({_h(0xB523)})
CALL pc_abdfq
LD ({_h(0xB54E)}),HL
LD ({_h(0xB550)}),DE
LD BC,({_h(0xB523)}+2)
CALL pc_abdfq
LD ({_h(0xB552)}),HL
LD ({_h(0xB554)}),DE
LD BC,({_h(0xB54E)})
ADD HL,BC
EX DE,HL
LD BC,({_h(0xB550)})
ADC HL,BC
LD A,H
OR A
JR NZ,zcb1
LD C,L
EX DE,HL
LD DE,({_h(0xB54E)})
LD A,({_h(0xB550)})
LD B,A
CALL pz_zfa
JR zcd1
zcb1:
LD C,H
LD H,L
LD L,D
LD DE,({_h(0xB54E)}+1)
LD A,({_h(0xB550)}+1)
LD B,A
CALL pz_zfa
zcd1:
CALL pz_zfclamp
LD ({_h(0xB533)}),A
LD A,C
LD ({_h(0xB534)}),A
LD BC,({_h(0xB523)}+4)
CALL pc_abdfq
LD A,E
LD IXL,A
LD A,D
LD IXH,A
PUSH HL
LD BC,({_h(0xB54E)})
ADD HL,BC
EX DE,HL
LD BC,({_h(0xB550)})
ADC HL,BC
LD ({_h(0xB560)}),HL
LD A,H
OR A
JR NZ,zcb2
LD C,L
EX DE,HL
POP DE
LD A,IXL
LD B,A
CALL pz_zfas
JR zcd2
zcb2:
LD ({_h(0xB55E)}),DE
LD C,H
LD H,L
LD L,D
POP DE
LD E,D
LD A,IXL
LD D,A
LD A,IXH
LD B,A
CALL pz_zfas
zcd2:
CALL pz_zfclamp
LD ({_h(0xB531)}),A
LD A,C
LD ({_h(0xB532)}),A
LD IX,({_h(0xB523)})
LD IY,({_h(0xB523)}+2)
CALL LB7_AC45
LD A,({_h(0xB54E)}+19)
OR A
JR NZ,zcr1
OR D
JR NZ,zcr2
LD A,E
zcr0:
LD DE,(pzv_vs)
LD BC,(pzv_vs+2)
CALL pz_zfuu
JR zcr3
zcr1:
LD A,D
LD L,H
LD H,E
JR zcr0
zcr2:
LD ({_h(0xB55A)}),HL
LD ({_h(0xB55C)}),DE
LD C,12
CALL pz_zfdivr
zcr3:
LD A,D
OR A
JR Z,zc2
LD HL,0xFFFF
LD DE,0x00FF
zc2:
LD A,({_h(0xB54A)})
LD C,A
LD A,({_h(0xB549)})
XOR C
JP M,zc3
XOR A
SUB L
LD L,A
LD A,0
SBC A,H
LD H,A
LD A,0
SBC A,E
LD E,A
LD A,0
SBC A,D
LD D,A
zc3:
LD ({_h(0xB581)}),HL
LD ({_h(0xB581)}+2),DE
LD C,4
CALL pz_zfdivr
LD ({_h(0xB54C)}),HL
PUSH DE
POP IX
LD IY,({_h(0xB531)})
CALL LB7_AC45
LD BC,({_h(0xB531)})
ADD HL,BC
LD ({_h(0xB585)}),HL
EX DE,HL
LD BC,0
ADC HL,BC
LD ({_h(0xB587)}),HL
LD IX,({_h(0xB54C)})
CALL LB7_AC45
LD HL,({_h(0xB585)})
ADD HL,DE
LD ({_h(0xB585)}),HL
RET NC
LD HL,({_h(0xB587)})
INC HL
LD ({_h(0xB587)}),HL
RET""")
