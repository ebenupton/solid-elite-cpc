# Native Z80 for B4: TAS2/TAL2/TA2 (normalise K3 into XX15, then falls into NORM).
# The shift count is the leading-zero count of W = (OR of mids):(OR of los)|1; W runs in IX, the three
# 16-bit vectors in HL, BC, DE.  All of K3 (zero page) is stored back as the 6502 leaves it.
O('B4',0xA400,0xA438,'''LD A,(0x14)
LD HL,0x17
OR (HL)
LD L,0x1A
OR (HL)
OR 1
LD IXL,A
LD A,(0x15)
LD L,0x18
OR (HL)
LD L,0x1B
OR (HL)
LD IXH,A
LD HL,(0x14)
LD BC,(0x17)
LD DE,(0x1A)
bzta1:
ADD IX,IX
JR C,bzta2
ADD HL,HL
SLA C
RL B
SLA E
RL D
ADD IX,IX
JR C,bzta2
ADD HL,HL
SLA C
RL B
SLA E
RL D
JP bzta1
bzta2:
LD (0x14),HL
LD (0x17),BC
LD (0x1A),DE
LD A,IXL
LD (0x1D),A
LB4_A423:
LD A,(0x15)
SRL A
LD HL,0x16
OR (HL)
LD (0x4A),A
LD A,(0x18)
SRL A
LD L,0x19
OR (HL)
LD (0x4B),A
LD A,(0x1B)
SRL A
LD L,0x1C
OR (HL)
LD (0x4C),A
LD B,0
LD D,0''')

# H_MVS4 (M:7F4C) is dead: its only caller (B4:B2B8) is inside the native MVEIT, which inlines it.  Its
# JMP MV5 would otherwise bind M's unit to MVEIT's entry for the partitioner.
O('M',0x7F4C,0x7F5F,'RET')
